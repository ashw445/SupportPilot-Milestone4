# Milestone 4 — Telecom Assistance Operations

This build turns the earlier complaint classifier into a telecom assistance workspace. The feature map below follows the supplied SupportPilot presentation.

| Presentation capability | Project implementation |
|---|---|
| Five-agent orchestrated workflow | `agents.py`: Diagnosis, Retrieval, Resolution, Validation and Escalation |
| Telecom complaint diagnosis | Telecom categories for connectivity, speed, billing, SIM, portability, plans, account care and outages |
| RAG-style knowledge retrieval | Local TF-IDF/cosine retrieval against `knowledge_base/knowledge.json` |
| Confidence-driven routing | 40% diagnosis + 40% retrieval similarity + 20% completeness; 70% threshold |
| P1–P4 severity and priority | `severity.py`; critical P1 cases are escalated |
| Jira escalation with ticket context | `jira_service.py` and `app.py` |
| SMTP customer update | `email_service.py` and `app.py` |
| Operations and SLA monitoring | Priority-based demo SLA clocks, active/met/breached status and overdue count |
| Seven-day volume analytics | `/analytics` dashboard |
| Ticket operations | Ticket search, filtering, case detail and status updates |

## Scope notes

- Jira and SMTP are optional integrations and need operator-provided credentials.
- The local knowledge base is a starter set and should be reviewed by telecom subject-matter experts.
- SLA values are demonstration defaults, not an operator contract.
- A trained telecom classifier can be loaded from `models/telecom_classifier_augmented.pkl`. Without it, the app uses its built-in keyword fallback.
- The included training CSV is synthetic starter data to demonstrate the training flow; it is not a benchmark or production training corpus.
- Network outage confirmation, account changes, billing adjustments and service provisioning remain human/operator responsibilities.
