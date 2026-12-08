"""Tools the agent can use besides document retrieval: read-only SQL and web search."""

from __future__ import annotations

import re
import sqlite3
import time
from pathlib import Path

from advrag import llm
from advrag.config import REPO_ROOT, SETTINGS, provider_of

DB_PATH = REPO_ROOT / "company" / "corvane" / "data" / "corvane.db"
MAX_ROWS = 50
FORBIDDEN = re.compile(
    r"\b(insert|update|delete|drop|alter|create|replace|attach|detach|pragma|vacuum)\b", re.IGNORECASE
)


def ensure_db() -> Path:
    if not DB_PATH.exists():
        import runpy

        runpy.run_path(str(DB_PATH.parents[1] / "build_db.py"), run_name="__main__")
    return DB_PATH


def schema() -> str:
    con = sqlite3.connect(f"file:{ensure_db().as_posix()}?mode=ro", uri=True)
    rows = con.execute("SELECT sql FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()
    con.close()
    return "\n\n".join(r[0] for r in rows)


def validate_sql(sql: str) -> str:
    """Allow exactly one read-only SELECT/WITH statement. Defense in depth: the connection is read-only too."""
    s = sql.strip().rstrip(";").strip()
    if ";" in s:
        raise ValueError("Only one statement is allowed")
    if not re.match(r"^(select|with)\b", s, re.IGNORECASE):
        raise ValueError("Only SELECT queries are allowed")
    if FORBIDDEN.search(s):
        raise ValueError("Query contains a forbidden keyword")
    return s


def run_sql(sql: str) -> dict:
    s = validate_sql(sql)
    con = sqlite3.connect(f"file:{ensure_db().as_posix()}?mode=ro", uri=True)
    try:
        cur = con.execute(s)
        cols = [d[0] for d in cur.description]
        rows = cur.fetchmany(MAX_ROWS + 1)
    finally:
        con.close()
    return {"sql": s, "columns": cols, "rows": rows[:MAX_ROWS], "truncated": len(rows) > MAX_ROWS}


SQL_PROMPT = """You write SQLite queries against Corvane Payments' internal database (fictional company).
Today's date is 2026-06-01. Amounts are in cents.

<schema>
{schema}
</schema>

Write ONE read-only SQL query that returns the data needed to answer the question. Match merchant names \
with LIKE and wildcards. Return only the SQL, with no explanation and no Markdown fences.
{error}
Question: {question}"""


def text_to_sql(question: str, retries: int = 1) -> dict:
    error = ""
    for attempt in range(retries + 1):
        raw = llm.complete(
            SQL_PROMPT.format(schema=schema(), question=question, error=error),
            model=SETTINGS.answer_model,
            max_tokens=800,
            effort="low",
        )
        sql = re.sub(r"^```(?:sql)?|```$", "", raw.strip(), flags=re.MULTILINE).strip()
        try:
            return run_sql(sql)
        except (ValueError, sqlite3.Error) as e:
            error = f"\nYour previous query failed with: {e}\nPrevious query: {sql}\n"
            if attempt == retries:
                return {"sql": sql, "error": str(e), "columns": [], "rows": []}
    raise AssertionError("unreachable")


def format_table(result: dict) -> str:
    if result.get("error"):
        return f"(query failed: {result['error']})"
    if not result["rows"]:
        return "(no rows)"
    head = " | ".join(result["columns"])
    body = "\n".join(" | ".join("" if v is None else str(v) for v in row) for row in result["rows"])
    return f"{head}\n{body}" + ("\n(truncated)" if result.get("truncated") else "")


WEB_SYSTEM = """Answer general payments-industry questions (card networks, banking codes, regulations) \
using web search. Be concise, and name the sources you used. These answers are general background, \
not Corvane policy."""


def web_search(question: str) -> dict:
    """Claude's server-side web search tool. Used only for general knowledge, never for Corvane facts."""
    if provider_of(SETTINGS.answer_model) != "anthropic":
        # The free providers have no built-in web search; say so instead of answering from memory.
        return {
            "text": "Web search is not enabled in the free-model configuration, so no web results "
            "are available. Tell the user this general question is outside Corvane's documentation.",
            "urls": [],
        }
    messages: list = [{"role": "user", "content": question}]
    tools = [{"type": "web_search_20260209", "name": "web_search", "max_uses": 3}]
    t0 = time.perf_counter()
    for _ in range(3):  # server tools can pause long turns; resume them
        msg = llm.client().messages.create(
            model=SETTINGS.answer_model,
            max_tokens=4000,
            system=WEB_SYSTEM,
            tools=tools,
            messages=messages,
            output_config={"effort": "low"},
        )
        llm.LEDGER.record(SETTINGS.answer_model, msg.usage, time.perf_counter() - t0)
        if msg.stop_reason != "pause_turn":
            break
        messages.append({"role": "assistant", "content": msg.content})
    text = "".join(b.text for b in msg.content if b.type == "text").strip()
    urls: list[dict] = []
    for b in msg.content:
        if b.type == "web_search_tool_result" and isinstance(b.content, list):
            urls += [{"title": r.title, "url": r.url} for r in b.content][:5]
    return {"text": text, "urls": urls[:5]}
