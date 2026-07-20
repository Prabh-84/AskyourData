import os
import re
import sqlite3
import json
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
load_dotenv()

from llm import call_llm
DB_PATH = os.path.join(os.path.dirname(__file__), "data.db")

app = FastAPI(title="AskYourData API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten to your frontend URL before real deployment
    allow_methods=["*"],
    allow_headers=["*"],
)


class QueryRequest(BaseModel):
    question: str


def get_schema_description() -> str:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [r[0] for r in cur.fetchall()]
    lines = []
    for t in tables:
        cur.execute(f"PRAGMA table_info({t})")
        cols = [f"{row[1]} ({row[2]})" for row in cur.fetchall()]
        lines.append(f"Table {t}: " + ", ".join(cols))
    conn.close()
    return "\n".join(lines)


# Only these statement types are allowed to run against the DB.
# Anything else (INSERT/UPDATE/DELETE/DROP/ALTER/ATTACH/PRAGMA...) is rejected
# before it ever touches sqlite3 -- this is the product-safety guardrail.
FORBIDDEN_PATTERN = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|ATTACH|DETACH|PRAGMA|REPLACE|TRUNCATE)\b",
    re.IGNORECASE,
)


def extract_sql(raw_llm_output: str) -> str:
    # Strip markdown code fences if the model wraps its answer in ```sql ... ```
    match = re.search(r"```(?:sql)?\s*(.*?)```", raw_llm_output, re.DOTALL | re.IGNORECASE)
    sql = match.group(1).strip() if match else raw_llm_output.strip()
    return sql.rstrip(";")


def validate_sql(sql: str):
    if not sql.strip().upper().startswith("SELECT"):
        raise HTTPException(400, "Only SELECT queries are allowed.")
    if FORBIDDEN_PATTERN.search(sql):
        raise HTTPException(400, "Query contains a disallowed keyword.")
    if ";" in sql:
        raise HTTPException(400, "Multiple statements are not allowed.")


def run_sql(sql: str):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(sql)
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/schema")
def schema():
    return {"schema": get_schema_description()}


@app.post("/query")
def query(req: QueryRequest):
    schema_text = get_schema_description()

    sql_system_prompt = (
        "You are a SQLite expert. Given a database schema and a natural language "
        "question, write ONE single SQLite SELECT query that answers it. "
        "Rules: only SELECT statements, no comments, no explanation -- return ONLY "
        "the SQL query, optionally wrapped in a ```sql code block. Never modify data."
    )
    sql_user_prompt = f"Schema:\n{schema_text}\n\nQuestion: {req.question}\n\nSQL query:"

    raw_sql = call_llm(sql_system_prompt, sql_user_prompt)
    sql = extract_sql(raw_sql)
    validate_sql(sql)

    try:
        rows = run_sql(sql)
    except sqlite3.Error as e:
        raise HTTPException(400, f"SQL execution failed: {e}")

    insight_system_prompt = (
        "You are a data analyst. Given a user's business question and the query "
        "results (as JSON), write a concise 1-3 sentence business insight in plain "
        "English. Mention concrete numbers from the data. No preamble."
    )
    insight_user_prompt = (
        f"Question: {req.question}\nResults (JSON): {json.dumps(rows[:50])}\n\nInsight:"
    )
    insight = "No data returned for this query."
    if rows:
        insight = call_llm(insight_system_prompt, insight_user_prompt)

    return {
        "question": req.question,
        "sql": sql,
        "rows": rows,
        "insight": insight.strip(),
    }
