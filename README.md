# Cloud-Lens
# CloudLens

AI-assisted AWS cost analyzer. Upload your cloud billing data, see where the money goes, get automatic waste alerts, and ask questions about your bill in plain English.

> Individual project for college  

## Problem Statement

Small teams and students often cannot tell why their cloud bill increased or which resources are wasting money, because billing data is large, technical and hard to read. CloudLens lets users upload AWS cost data, view it on a dashboard, and receive automatic alerts for cost spikes and untagged resources. A RAG-based chatbot answers questions about the bill, and an automated weekly report is sent through n8n.

## Features

- [x] FastAPI backend with PostgreSQL (Docker Compose)
- [x] Health check endpoint
- [ ] User registration and login (JWT, roles: admin / viewer)
- [ ] AWS cost CSV upload and parsing
- [ ] Cost summary by service and date
- [ ] Waste detection (cost spikes, untagged resources, top-cost services)
- [ ] RAG chatbot for cost questions
- [ ] MCP server exposing cost tools
- [ ] Weekly cost report via n8n
- [ ] CI/CD with GitHub Actions
- [ ] Deployment on AWS

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12, FastAPI |
| Database | PostgreSQL 16, SQLAlchemy |
| AI | RAG, LLM API, MCP |
| Automation | n8n |
| DevOps | Docker, Docker Compose, GitHub Actions |
| Cloud | AWS |

## Architecture

```
User -> Frontend -> FastAPI -> PostgreSQL
                      |-> Waste detection rules
                      |-> RAG chatbot -> LLM
                      |-> MCP server (cost tools)
n8n -> /reports/weekly -> Discord / Email
GitHub Actions -> test -> build -> deploy to AWS
```

A detailed architecture diagram will be added in `docs/`.

## Getting Started

### Prerequisites

- Git
- Docker Desktop (running)

### Run locally

```bash
git clone https://github.com/<your-username>/cloudlens.git
cd cloudlens
cp .env.example .env        # Windows PowerShell: copy .env.example .env
docker compose up --build
```

Then open:

- Health check: http://localhost:8000/health
- Interactive API docs: http://localhost:8000/docs

### Stop

```bash
docker compose down
```

## Project Structure

```
cloudlens/
├── app/                  # FastAPI application
├── tests/                # Automated tests
├── docs/                 # Problem statement, requirements, AI usage log
├── .github/workflows/    # CI/CD pipelines
├── Dockerfile
├── docker-compose.yml
└── .env.example
```

## API Endpoints

| Method | Endpoint | Description | Status |
|---|---|---|---|
| GET | `/health` | API and database status | Done |
| POST | `/auth/register` | Create account | Planned |
| POST | `/auth/login` | Log in, receive token | Planned |
| POST | `/costs/upload` | Upload cost CSV | Planned |
| GET | `/costs/summary` | Cost summary | Planned |
| GET | `/insights/waste` | Waste detection results | Planned |
| POST | `/chat` | Ask questions about costs | Planned |
| GET | `/reports/weekly` | Weekly report data | Planned |

## Testing

```bash
# instructions will be added once tests exist
```

## Documentation

- [Problem statement](docs/problem-statement.md)
- [Requirements](docs/requirements.md)
- [AI usage log](docs/ai-usage-log.md)

## AI Usage

AI tools were used during development as required by the course. Every use is recorded in the [AI usage log](docs/ai-usage-log.md), including the prompt, the output, and what was changed or rejected.

## License

For academic use.
