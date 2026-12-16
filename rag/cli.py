"""Command line: `rag --help`."""
from __future__ import annotations

import json
import logging

import typer

from . import db, status
from .config import get_settings

app = typer.Typer(no_args_is_help=True, add_completion=False)


def _setup(verbose: bool = False) -> None:
    logging.basicConfig(level=logging.DEBUG if verbose else logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    db.migrate()


def _engine():
    from .sync.engine import SyncEngine

    return SyncEngine(get_settings())


def _answerer(index: str | None = None):
    from .answer import Answerer
    from .providers import make_llm
    from .rerank import make_reranker
    from .retrieval import Retriever

    s = get_settings()
    if index:
        with db.connect() as conn:
            db.chunk_table(index)  # validates the name
            if db.get_state(conn, f"index:{index}:model") is None:
                raise typer.BadParameter(f"index {index} does not exist")
    return Answerer(Retriever(s, index=index, reranker=make_reranker(s)), make_llm(s),
                    retry_not_found=s.retry_not_found)


@app.command("init-db")
def init_db() -> None:
    """Create tables and the default index."""
    _setup()
    typer.echo("database ready")


@app.command("full-sync")
def full_sync(verbose: bool = False) -> None:
    """Index every page in CONFLUENCE_SPACES (first run, or after a long outage)."""
    _setup(verbose)
    typer.echo(json.dumps(_engine().full_sync(), indent=2))


@app.command()
def poll() -> None:
    """Queue pages changed since the last poll, then process them."""
    _setup()
    eng = _engine()
    typer.echo(f"found {eng.poll_once()} changed pages")
    typer.echo(f"processed {eng.drain()} jobs")


@app.command()
def reconcile() -> None:
    """Compare Confluence with the index and fix every difference."""
    _setup()
    eng = _engine()
    typer.echo(json.dumps(eng.reconcile(), indent=2))
    typer.echo(f"processed {eng.drain()} jobs")


@app.command()
def run() -> None:
    """Long-running sync worker: processes the queue, polls, and reconciles nightly."""
    _setup()
    _engine().run_forever()


@app.command()
def ask(question: str, user: str = typer.Option(None, help="user id for the access policy"),
        debug: bool = False, index: str = typer.Option(None, help="search this index instead of the active one")) -> None:
    """Ask a question from the terminal."""
    _setup()
    from .access import AccessPolicy

    s = get_settings()
    spaces = AccessPolicy.load(s.confluence_spaces, s.access_policy_file).spaces_for(user)
    ans = _answerer(index).ask(question, spaces, debug=debug)
    typer.echo(ans.answer)
    for c in ans.citations:
        typer.echo(f"  [{c.n}] {c.title} ({c.space}) - updated {c.last_modified or '?'} - {c.url}")
    if debug:
        typer.echo(json.dumps(ans.retrieval, indent=2, default=str))


@app.command("eval")
def eval_cmd(csv_path: str, out: str = "eval/results.csv", judge: bool = typer.Option(
        False, help="use the LLM to grade answers against expected answers"),
        index: str = typer.Option(None, help="evaluate this index instead of the active one")) -> None:
    """Run a question set and report retrieval hit rate, abstention and answer accuracy."""
    _setup()
    from .evaluate import load, run as run_eval
    from .providers import make_llm

    s = get_settings()
    summary = run_eval(_answerer(index), load(csv_path), s.confluence_spaces, make_llm(s) if judge else None, out)
    typer.echo(json.dumps(summary, indent=2))


@app.command("rebuild-index")
def rebuild_index(name: str, model: str = typer.Option(None), dim: int = typer.Option(None),
                  query_prefix: str = typer.Option(None, help="text put before every question, e.g. "
                                                   "'task: search result | query: ' for embeddinggemma"),
                  doc_prefix: str = typer.Option(None, help="text put before every chunk, e.g. 'title: none | text: '")) -> None:
    """Build a new index (e.g. new embedding model) next to the live one."""
    _setup()
    n = _engine().rebuild_index(name, model, dim, query_prefix, doc_prefix)
    typer.echo(f"index {name} built ({n} jobs). Check it with `rag eval`, then `rag activate-index {name}`.")


@app.command("activate-index")
def activate_index(name: str, drop_old: bool = False) -> None:
    """Switch searches to another index in one step."""
    _setup()
    from .sync.engine import SyncEngine

    SyncEngine.activate_index(name, drop_old)
    typer.echo(f"active index is now {name}")


@app.command()
def slack() -> None:
    """Run the Slack bot (Socket Mode). The API must be running."""
    _setup()
    from .slack_bot import run as run_bot

    run_bot(get_settings())


@app.command("drop-index")
def drop_index(name: str) -> None:
    """Delete an index that isn't the active one."""
    _setup()
    from .sync.engine import SyncEngine

    try:
        SyncEngine.drop_index(name)
    except ValueError as e:
        raise typer.BadParameter(str(e)) from e
    typer.echo(f"index {name} dropped")


@app.command("status")
def status_cmd() -> None:
    """Index size, queue depth, freshness lag."""
    _setup()
    typer.echo(json.dumps(status.collect(), indent=2, default=str))


if __name__ == "__main__":
    app()
