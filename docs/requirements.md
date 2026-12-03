# Requirements

## Functional
1. Users can register and log in (roles: admin, viewer)
2. Users can upload an AWS cost CSV
3. Users can view cost summaries by service and date
4. System detects waste (cost spikes, untagged resources, top-cost services)
5. Users can ask questions about their costs via an AI chatbot (RAG)
6. A weekly cost report is sent automatically (n8n)

## Non-functional
- Runs with Docker Compose
- Automated tests run on every push (GitHub Actions)
- Deployable to AWS