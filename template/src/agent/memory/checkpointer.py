"""For cli.py only: langgraph dev brings its own memory."""

import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager

from langgraph.checkpoint.sqlite import SqliteSaver


@contextmanager
def open_checkpointer(path: str = "checkpoints.db") -> Iterator[SqliteSaver]:
    """One terminal at a time: every terminal goes on with the same conversation, so two would mix it up."""
    with closing(sqlite3.connect(f"{path}.lock", timeout=0, isolation_level=None)) as lock:
        try:
            lock.execute("BEGIN EXCLUSIVE")  # ends with the process, even when it is killed
        except sqlite3.OperationalError as error:
            if error.sqlite_errorcode != sqlite3.SQLITE_BUSY:
                raise
            message = "Another terminal is open in this folder. Close it, or start in another folder."
            raise SystemExit(message) from None
        with SqliteSaver.from_conn_string(path) as saver:
            yield saver
