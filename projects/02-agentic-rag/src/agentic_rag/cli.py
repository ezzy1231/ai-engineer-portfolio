"""Command line: `agentic-rag ask | graph | eval | serve`."""

from __future__ import annotations

import json

import typer
from rich.console import Console
from rich.markdown import Markdown

app = typer.Typer(
    add_completion=False, help="Agentic RAG (LangGraph) over the Corvane Payments knowledge base"
)
console = Console()


@app.command()
def ask(question: str, audience: str = "public") -> None:
    """Run the agent and print the answer plus every step it took."""
    from advrag import llm

    from .graph import run

    out = run(question, audience)  # type: ignore[arg-type]
    for i, s in enumerate(out["trace"], 1):
        detail = {k: v for k, v in s.items() if k != "step"}
        console.print(f"[cyan]{i:>2}. {s['step']:<15}[/] [dim]{json.dumps(detail)[:160]}[/]")
    console.rule()
    console.print(Markdown(out["answer"]))
    console.print(f"[dim]cost: ${llm.LEDGER.cost():.4f}[/]")


@app.command()
def graph() -> None:
    """Print the agent graph as Mermaid (paste into the README or mermaid.live)."""
    from .graph import GRAPH

    console.print(GRAPH.get_graph().draw_mermaid())


@app.command("eval")
def evaluate(
    limit: int = typer.Option(None), agentic_only: bool = False, allow_partial: bool = False
) -> None:
    """Compare the agent with single-pass RAG (needs an LLM key). Resumes interrupted runs."""
    from .evaluate import evaluate as run

    summary = run(include_baseline_set=not agentic_only, limit=limit, allow_partial=allow_partial)
    console.print_json(json.dumps(summary))


@app.command()
def serve(host: str = "127.0.0.1", port: int = 8001) -> None:
    """Start the API and the agent UI."""
    import uvicorn

    uvicorn.run("agentic_rag.api:app", host=host, port=port)


if __name__ == "__main__":
    app()
