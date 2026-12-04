# Chat with PDF

Upload a PDF and ask questions about it. Answers are generated with RAG and cite the source passages.

**Stack:** FastAPI, MySQL (SQLAlchemy), ChromaDB, Google Gemini · React, TypeScript, Vite, Tailwind, shadcn/ui, Redux Toolkit + RTK Query · JWT auth with server-side logout.

## How it works
PDF → text → chunks → Gemini embeddings → ChromaDB. A question is embedded, the closest chunks are retrieved, and Gemini answers using only that context.

## Run locally
```bash
# backend (needs MySQL running and a .env, see below)
python -m venv env && source env/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# frontend
cd frontend && npm install && npm run dev   # http://localhost:5173
```

## Backend environment variables
| Variable | Purpose |
|---|---|
| `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE` | MySQL connection |
| `GEMINI_API_KEY` | Gemini embeddings + answers |
| `JWT_SECRET_KEY` | Long random string (`openssl rand -hex 32`) |
| `JWT_ALGORITHM` | Default `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Default `30` |
| `CORS_ORIGINS` | Comma-separated frontend origins (default: localhost:5173) |
| `CHROMA_PATH` | Vector store folder (default `./chroma_db`; use a persistent volume in production) |
| `MAX_DOCUMENTS_PER_USER` | Default `10` |
| `RATE_LIMIT_ENABLED` | Default `true` |
| `SQL_ECHO` | Default `false` |

Frontend: `VITE_API_URL` = backend URL (see `frontend/.env.example`).

## Deploy
- **Backend + MySQL:** Railway. Deploy from the `Dockerfile`, add a MySQL service, mount a volume at `/data`, set the variables above.
- **Frontend:** Vercel with root directory `frontend` and `VITE_API_URL` set. `frontend/vercel.json` handles SPA routing.
- After the frontend URL exists, set `CORS_ORIGINS` on the backend to it.

## Tests
```bash
pytest tests -q
```
