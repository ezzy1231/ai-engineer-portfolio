"""Assemble deploy/vercel/build/: everything the serverless function needs, nothing it doesn't.

Run from the repo root with the deploy requirements (no PyTorch):

    uv run --no-project --python 3.12 --with-requirements deploy/vercel/requirements.txt \
        python deploy/vercel/prepare.py

Then deploy with `npx vercel deploy deploy/vercel/build --prod`.
"""

from __future__ import annotations

import os
import runpy
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
BUILD = HERE / "build"

KEEP = shutil.ignore_patterns("__pycache__", "*.pyc", "evaluate.py", "cli.py")


def copy(src: str, dst: str | None = None, **kw) -> None:
    s, d = REPO / src, BUILD / (dst or src)
    d.parent.mkdir(parents=True, exist_ok=True)
    if s.is_dir():
        shutil.copytree(s, d, **kw)
    else:
        shutil.copy2(s, d)


def main() -> None:
    link = HERE / ".vercel"  # Vercel project link survives rebuilds
    if BUILD.exists():
        if (BUILD / ".vercel").exists() and not link.exists():
            shutil.copytree(BUILD / ".vercel", link)
        for item in BUILD.iterdir():  # empty it; the folder itself may be open in a shell
            shutil.rmtree(item) if item.is_dir() else item.unlink()
    BUILD.mkdir(exist_ok=True)
    if link.exists():
        shutil.copytree(link, BUILD / ".vercel")

    # Code and UIs, laid out like the repo so the packages find the corpus and database the same way.
    for p in ("01-advanced-rag/src/advrag", "02-agentic-rag/src/agentic_rag"):
        copy(f"projects/{p}", ignore=KEEP)
    for p in ("01-advanced-rag", "02-agentic-rag"):
        copy(f"projects/{p}/static")
    copy("company/corvane/docs")
    db = REPO / "company/corvane/data/corvane.db"
    if not db.exists():
        runpy.run_path(str(REPO / "company/corvane/build_db.py"), run_name="__main__")
    copy("company/corvane/data/corvane.db")
    for f in ("app.py", "requirements.txt", "vercel.json", ".python-version"):
        shutil.copy2(HERE / f, BUILD / f)

    # Precompute the vectors and download the ONNX models with the same settings the function uses.
    os.environ.update(
        MODEL_RUNTIME="onnx",
        VECTOR_STORE="numpy",
        INDEX_DIR=str(BUILD / "index"),
        MODEL_CACHE_DIR=str(BUILD / "models"),
    )
    sys.path[:0] = [str(BUILD / "projects/01-advanced-rag/src")]
    from advrag.retriever import DEFAULT_CONFIG, get_index, rerank_scores

    idx = get_index(DEFAULT_CONFIG)
    rerank_scores("warm up", ["download the reranker"])
    for lock in (BUILD / "models").rglob("*.lock"):
        lock.unlink()
    size = sum(f.stat().st_size for f in BUILD.rglob("*") if f.is_file()) / 1e6
    print(f"Built {BUILD} ({len(idx.chunks)} chunks, {size:.0f} MB before dependencies)")


if __name__ == "__main__":
    main()
