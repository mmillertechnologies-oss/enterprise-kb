# 🏢 Enterprise Knowledge Base — Multi-Tenant RAG

A secure, production-grade RAG system where different teams have completely isolated document collections. Engineering can't see Marketing's documents. HR can't see Finance's data. Built for real enterprise deployments.

**[🔴 Live Demo](https://your-app.streamlit.app)**

---

## What It Does

- **Team login** — each team has their own credentials
- **Isolated knowledge bases** — complete data separation between teams
- **Document Q&A** — upload PDFs, ask questions, get grounded answers
- **Admin dashboard** — see all teams, usage stats, and full audit log
- **Audit trail** — every login, upload, and query is logged

---

## Demo Credentials

| Team | Username | Password |
|---|---|---|
| Admin | admin | admin123 |
| Engineering | engineering | eng123 |
| Marketing | marketing | mkt123 |
| HR | hr | hr123 |
| Finance | finance | fin123 |

---

## Architecture

```
User logs in with team credentials
        ↓
Authenticated → isolated session
        ↓
Uploads documents → stored in team-specific FAISS index
        ↓
Asks question → searches ONLY their team's index
        ↓
GPT-4o-mini generates grounded answer
        ↓
All actions logged to audit trail
        ↓
Admin can see all teams, stats, and audit log
```

---

## Run Locally

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
# Add OPENAI_API_KEY to .env
streamlit run streamlit_app.py
```

---

## Key Interview Talking Point

> "I built a multi-tenant RAG system where each team has completely isolated vector stores. When Engineering uploads a document, it goes into a FAISS index namespaced to their team. When Marketing queries the system, the retriever only searches Marketing's index — there's no way for one team to access another team's data. Every action is logged to an audit trail, and the admin dashboard shows usage across all teams. This is how enterprise AI actually needs to be deployed in regulated industries."
