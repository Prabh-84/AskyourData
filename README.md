# AskYourData — Natural Language Analytics Assistant

Ask business questions in plain English. Get back the SQL query, the data, a chart, and a
one-line business insight — powered by an LLM that translates language into SQL and SQL
results into insight.

## Why this project

Built as a demonstration project touching Python, SQL, GenAI, and React — the core stack
for turning business problems into data problems and shipping them as usable MVPs.

## Architecture

```
┌─────────────┐   question    ┌──────────────┐   SQL query   ┌────────────┐
│   React UI   │ ────────────▶│  FastAPI      │──────────────▶│  SQLite DB │
│ (Vite)       │               │  backend      │◀──────────────│ (seeded)   │
│              │◀──────────────│  + LLM calls  │   result rows │            │
└─────────────┘  SQL, rows,   └──────────────┘                └────────────┘
                  chart, insight        │
                                         ▼
                                 LLM provider
                          (Gemini / Groq / OpenAI / Anthropic)
```

**Flow for every question:**
1. Frontend sends the natural-language question to `POST /query`.
2. Backend introspects the live SQLite schema and asks the LLM to write **one SELECT
   statement** that answers the question.
3. The generated SQL is validated against a guardrail (SELECT-only, no destructive
   keywords, no multi-statement injection) before it ever touches the database.
4. The query runs, and the result rows are sent back to the LLM to produce a short,
   human-readable business insight.
5. Frontend renders the SQL (collapsible, for transparency), an auto-generated bar chart
   when the shape of the data supports one, a results table, and the insight.

## Product/safety decisions worth calling out

- **SELECT-only guardrail**: the backend rejects any generated SQL that isn't a single
  SELECT statement, blocking INSERT/UPDATE/DELETE/DROP/ALTER/ATTACH/PRAGMA and
  multi-statement injection — this is what makes it safe to point an LLM at a real
  database rather than a toy sandbox.
- **Provider-agnostic LLM layer** (`backend/llm.py`): swapping between Gemini, Groq,
  OpenAI, or Anthropic is a one-line env var change, not a code change — useful while
  evaluating free-tier options, and mirrors how a real product would stay
  vendor-flexible.
- **Schema introspected at query time**, not hardcoded — so the assistant stays correct
  if the underlying tables change.

## Tech stack

- **Backend**: Python, FastAPI, SQLite
- **GenAI**: text-to-SQL + result-to-insight, via a pluggable LLM client
- **Frontend**: React (Vite), Recharts
- **Data**: seeded e-commerce dataset (customers, products, orders, order_items) —
  swap in your own CSV/DB easily

## Running locally

### 1. Backend
```bash
cd backend
python -m venv venv && source venv/bin/activate   # optional but recommended
pip install -r requirements.txt
python seed_db.py                # creates data.db with sample data
cp .env.example .env             # then fill in LLM_PROVIDER + the matching API key
uvicorn main:app --reload --port 8000
```

### 2. Frontend
```bash
cd frontend
npm install
cp .env.example .env             # VITE_API_URL=http://localhost:8000
npm run dev
```

Open the printed localhost URL, try one of the example question chips, or ask your own.

## Getting a free LLM API key (pick one)

- **Gemini** (recommended, generous free tier): https://aistudio.google.com/apikey
- **Groq** (very fast inference, free tier): https://console.groq.com/keys
- OpenAI / Anthropic also supported if you have keys already.

Set `LLM_PROVIDER` in `backend/.env` to match whichever you choose.

## Deploying

- **Backend**: Render / Railway (free tier) — point the start command at
  `uvicorn main:app --host 0.0.0.0 --port $PORT`
- **Frontend**: Vercel / Netlify — set `VITE_API_URL` to your deployed backend URL

## Example questions to try

- "What are the top 5 products by revenue?"
- "Which city has the most customers?"
- "What is the total revenue by category?"
- "How many orders were cancelled vs completed?"
- "Who are the top 3 customers by total spend?"

## Possible extensions

- Swap the seeded SQLite DB for a CSV upload endpoint
- Add conversation memory so follow-up questions ("now break that down by month")
  work without repeating context
- Add query result caching to cut LLM calls on repeated questions
- Auth + per-user query history
