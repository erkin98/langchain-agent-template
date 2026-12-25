import sqlite3
from hashlib import sha256
from typing import Any

from langchain_core.messages import ToolMessage
from langchain_core.runnables import RunnableConfig
from langgraph.types import interrupt

from agent.configuration import notes_db
from agent.memory import store
from agent.state import State


def ask(question: dict[str, Any]) -> dict[str, Any]:
    while True:  # only an answer that repeats the question's id counts, yes or no
        answer = interrupt(question)
        if isinstance(answer, dict) and answer.get("id") == question["id"]:
            return answer


def approve_and_save(state: State, config: RunnableConfig) -> dict[str, Any]:
    ai: Any = state["messages"][-1]
    keys: dict[int, str] = {}
    answers: dict[int, dict[str, Any]] = {}
    failed: dict[int, str] = {}
    # Ask everything first: this node runs again from the top after each answer.
    for n, call in enumerate(ai.tool_calls):
        text = call["args"].get("text")
        if call["name"] == "save_note" and isinstance(text, str):
            # Our own id, because a model can repeat its ids or leave them out.
            digest = sha256(text.encode(errors="replace")).hexdigest()[:16]
            keys[n] = f"{config['configurable']['thread_id']}:{ai.id}:{n}:{digest}"
            try:
                saved = store.has(notes_db(), keys[n])
            except sqlite3.Error as error:
                failed[n] = f"not saved: {error}"
                continue
            if not saved:  # saved just before a crash: don't ask again
                answers[n] = ask({"tool": call["name"], "args": call["args"], "id": keys[n]})
    results = []
    for n, call in enumerate(ai.tool_calls):
        # Never raise from here on: LangGraph would keep the yes, and a later "no" would still save.
        try:
            if n in failed:
                text = failed[n]
            elif call["name"] == "list_notes":
                text = str(store.all_notes(notes_db()))
            elif call["name"] != "save_note":
                text = f"nothing done: approve_and_save.py does not know {call['name']}"
            # In keys but not in answers: it was saved before, so we did not ask.
            elif n in keys and (n not in answers or answers[n].get("approve") == call["args"]):
                store.save(notes_db(), keys[n], call["args"]["text"])
                text = "saved"
            else:
                text = "not saved"
        except sqlite3.Error as error:
            text = f"not saved: {error}" if n in keys else f"the notes can't be read: {error}"
        results.append(ToolMessage(text, tool_call_id=call["id"] or ""))
    return {"messages": results}
