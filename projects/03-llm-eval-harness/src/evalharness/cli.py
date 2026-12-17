from __future__ import annotations

import typer

from . import label as label_page
from . import report as reporting
from . import runs

app = typer.Typer(add_completion=False, help="Test the LLM judge before trusting its grades.")


@app.command()
def planted(model: str, prompt: list[str] = ["holistic", "checklist"], workers: int = 3) -> None:  # noqa: B006
    """Grade the short planted answers, where the right grade is known."""
    runs.run_grades(runs.planted(), "planted", prompt, model, workers)


@app.command()
def long(model: str, prompt: list[str] = ["holistic", "checklist"], workers: int = 3) -> None:  # noqa: B006
    """Grade real, full-length answers with planted mistakes."""
    runs.run_grades(runs.long_answers(), "long", prompt, model, workers)


@app.command()
def pairs(model: str, workers: int = 3) -> None:
    """Compare answers in both orders to measure position and length bias."""
    runs.run_pairs(model, workers)


@app.command()
def search(model: str, workers: int = 3) -> None:
    """Show the judge a failed search next to wrong refusals. Does it excuse them?"""
    runs.run_grades(runs.failed_search(), "search", ["holistic"], model, workers)


@app.command()
def repeat(model: str, times: int = 10, workers: int = 3) -> None:
    """Grade the same disputed answers several times. Does the grade change?"""
    runs.run_repeats(model, times, workers)


@app.command()
def real(model: str, prompt: list[str] = ["checklist"], workers: int = 3) -> None:  # noqa: B006
    """Grade the real answers from projects 01 and 02 again."""
    runs.run_grades(runs.real_answers(), "real", prompt, model, workers)


@app.command()
def label(port: int = 8003) -> None:
    """Open the page where a person labels 50 real answers."""
    label_page.serve(port)


@app.command()
def report() -> None:
    """Write REPORT.md and report.html from the saved results."""
    reporting.write()
    print((runs.RESULTS / "REPORT.md").read_text("utf-8"))


@app.command()
def gate(model: str, prompt: str, max_false_pass: float = 0.05, max_false_fail: float = 0.05) -> None:
    """Exit with an error if the judge makes too many mistakes (used in CI)."""
    problems = reporting.gate(model, prompt, max_false_pass, max_false_fail)
    for p in problems:
        print(f"FAIL: {p}")
    if problems:
        raise typer.Exit(1)
    print("PASS")
