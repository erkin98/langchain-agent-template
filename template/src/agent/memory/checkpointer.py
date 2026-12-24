"""For cli.py only: langgraph dev brings its own memory."""

from typing import Any

from langgraph.checkpoint.sqlite import SqliteSaver


def open_checkpointer(path: str = "checkpoints.db") -> Any:
    return SqliteSaver.from_conn_string(path)
