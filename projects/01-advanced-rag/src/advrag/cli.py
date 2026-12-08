"""Command line: `advrag index | search | ask | eval-retrieval | eval-answers | serve`."""

from __future__ import annotations

import json

import typer
from rich.console import Console
from rich.markdown import Markdown
from rich.table import Table

from .retriever import RetrievalConfig, get_index, retrieve

app = typer.Typer(add_completion=False, help="Advanced RAG over the Corvane Payments knowledge base")
console = Console()


@app.command()
def index(chunking: str = "markdown", contextual: bool = False) -> None:
    """Build (or refresh) the vector + keyword index for a chunking strategy."""
    idx = get_index(RetrievalConfig(chunking=chunking, contextual=contextual))
    console.print(f"[green]Indexed {len(idx.chunks)} chunks[/] into collection {idx.collection}")


@app.command()
def search(query: str, audience: str = "public", k: int = 5) -> None:
    """Show the retrieved chunks for a query (no LLM call)."""
    table = Table("#", "relevance", "doc", "section")
    for i, h in enumerate(retrieve(query, RetrievalConfig(top_k=k), audience), 1):
        table.add_row(
            str(i), f"{h.relevance:.3f}" if h.relevance is not None else "-", h.chunk.doc_id, h.chunk.section
        )
    console.print(table)


@app.command()
def ask(question: str, audience: str = "public") -> None:
    """Answer a question with citations (streams the answer)."""
    from . import llm
    from .generate import answer_stream

    sources, chunks = answer_stream(question, audience=audience)
    text = ""
    for t in chunks:
        text += t
    console.print(Markdown(text))
    for s in sources:
        console.print(f"[dim][{s.n}] {s.title} ({s.path})[/]")
    console.print(f"[dim]LLM usage: {json.dumps(llm.LEDGER.snapshot())}[/]")


@app.command("eval-retrieval")
def eval_retrieval(
    include_llm: bool = typer.Option(None, help="Run LLM-based configs (HyDE, multi-query, contextual)"),
) -> None:
    """Run the retrieval ablation study and write evals/results/ABLATION.md."""
    from .evaluate import run_ablations

    run_ablations(include_llm)
    console.print("[green]Wrote evals/results/ABLATION.md[/]")


@app.command("eval-answers")
def eval_answers(
    limit: int = typer.Option(None, help="Only the first N questions"),
    allow_partial: bool = typer.Option(False, help="Write results even if some questions hit rate limits"),
) -> None:
    """End-to-end answer evaluation with an LLM judge (needs an LLM key). Resumes interrupted runs."""
    from .evaluate import eval_answers as run

    console.print_json(json.dumps(run(limit, allow_partial=allow_partial)))


@app.command()
def serve(host: str = "127.0.0.1", port: int = 8000) -> None:
    """Start the API and chat UI."""
    import uvicorn

    uvicorn.run("advrag.api:app", host=host, port=port)


if __name__ == "__main__":
    app()
