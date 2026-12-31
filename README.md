# SupportPilot — AI-Powered Telecom Assistance Platform

**Telecommunications Industry | Team C | Milestone 4**

SupportPilot is a telecom customer-assistance workspace for mobile, prepaid/postpaid, 4G/5G, broadband/fibre, SIM/eSIM, recharge, billing, plan and account issues. It combines a five-agent workflow with a ticket desk, knowledge-base retrieval, priority routing, optional Jira escalation and optional SMTP customer updates.

## Telecom assistance capabilities

- **Telecom complaint classification:** identifies a telecom support category using an optional Scikit-learn model or a built-in keyword fallback.
- **P1–P4 severity:** flags critical outages and high-impact connectivity failures.
- **Five-agent workflow:** Diagnosis, Retrieval, Resolution, Validation and Escalation.
- **Telecom knowledge base:** troubleshooting guidance for mobile coverage, fibre/ONT, speed, billing, recharge, SIM/eSIM, number portability, plans and account support.
- **Confidence-driven routing:** score = 40% diagnosis + 40% retrieval similarity + 20% resolution completeness. Scores below 70% are escalated.
- **Safety routing:** P1 critical cases and uncertain classifications are not auto-closed.
- **Ticket desk:** customer/service context, search, filtering, ticket detail and status updates.
- **SLA monitoring:** default targets P1 1h, P2 4h, P3 24h and P4 72h; analytics shows overdue active tickets.
- **Integrations:** Jira issue creation for escalations and SMTP email for high-confidence resolutions. Both are optional and report honestly when unconfigured.
- **Analytics:** category counts, ticket status, priority and SLA breach metrics.

## Architecture

| Layer | Components |
|---|---|
| Presentation | Flask templates, Bootstrap 5, custom CSS |
| Application | Python, Flask routes, JSON endpoints |
| AI & agents | Scikit-learn / keyword fallback, TF-IDF retrieval, five Python agents |
| Data & services | SQLite, JSON knowledge base, Jira REST API, SMTP |

## Project structure

```text
SupportPilot/
├── app.py
├── agents.py
├── classifier.py
├── severity.py
├── database.py
├── jira_service.py
├── email_service.py
├── knowledge_base/
│   └── knowledge.json
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── tickets.html
│   ├── ticket_details.html
│   ├── analytics.html
│   └── error.html
├── static/css/style.css
├── requirements.txt
├── .env.example
└── README.md
```

## Run locally

Python 3.10+ is recommended.

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

Copy `.env.example` to `.env`, then configure optional integrations. Start:

```bash
python app.py
```

Open `http://127.0.0.1:5000`.

The included project uses a built-in telecom keyword classifier if a trained model is not present. A small, clearly labelled synthetic starter dataset is included at `data/telecom_ml_dataset.csv`; it is for demonstrating the training pipeline only, not for production evaluation. Run `python train_classifier.py` to train a starter model at `models/telecom_classifier_augmented.pkl`.

## Routes

| Route | Purpose |
|---|---|
| `/` | Telecom assistance dashboard and new request form |
| `/tickets` | Search and filter ticket queue |
| `/ticket/<id>` | Ticket diagnosis, guidance and case operations |
| `/analytics` | Operations and SLA analytics |
| `/classify` or `/tickets` (POST) | Create and process a ticket |
| `/api/analytics` | Analytics JSON |
| `/health` | Health check |

### API example

```bash
curl -X POST http://127.0.0.1:5000/classify \
  -H "Content-Type: application/json" \
  -d '{
    "complaint": "My fibre broadband is down and the LOS light is red",
    "service_type": "Broadband / Fibre",
    "service_area": "682001",
    "customer_email": "customer@example.com"
  }'
```

## Agent workflow

1. Diagnosis classifies the complaint and carries the classifier confidence.
2. Retrieval searches the telecom knowledge base using TF-IDF and cosine similarity.
3. Resolution turns the matched article into ordered troubleshooting steps.
4. Validation scores diagnosis, retrieval and completeness using the weighted formula above.
5. Escalation routes low-confidence, uncertain or P1 cases to human support and attempts Jira creation when configured.

## Jira and SMTP

Jira is enabled when `JIRA_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN` and `JIRA_PROJECT_KEY` are configured. SMTP is enabled when `SMTP_EMAIL` and `SMTP_PASSWORD` are configured. For Gmail, use an app password where applicable. Never commit `.env` or real credentials.

## Important limitations and governance

- The included keyword fallback is a starter classifier, not a carrier-grade trained model. Train and validate a model on representative, consented and appropriately anonymised telecom ticket data before production use.
- TF-IDF retrieval is a lightweight local retrieval method, not a hosted generative RAG model. Resolution steps are drawn from knowledge articles; they are not live network diagnostics.
- SLA durations are demo defaults and should be aligned with the operator's contractual service levels.
- Jira and email require external credentials and network access. A missing integration is reported rather than represented as successful.
- Do not collect passwords, OTPs, full payment-card details or unnecessary identity documents. Verify account ownership using the operator's approved process before account changes.
- A human agent must verify outage status, account entitlements, billing adjustments and any action affecting a live telecom service.

## Development checks

```bash
python -m compileall .
python -m unittest discover -s tests -v
```
## Team Members

Ashwin Raghu (Me)
Kajal Singh
Dhanusree Narasimhan
Deepthi Rampilla
Jayasri
Srikanth

## About this project
This is part of the Infosys Springboard Intership
