from itertools import takewhile
from typing import Any

from langchain.chat_models import init_chat_model
from langchain_core.messages import SystemMessage, ToolMessage
from langgraph.runtime import Runtime

from agent.configuration import Context
from agent.fake import FakeModel
from agent.state import State
from agent.tools.notes import TOOLS

# Not "not saved": after a crash the note can be in the store although the reply is missing.
NO_REPLY = "No answer. Call list_notes to see what is saved."


def load_model(name: str) -> Any:
    return FakeModel() if name == "fake" else init_chat_model(name)


def close_open_calls(messages: list[Any]) -> list[Any]:
    """Every tool call needs a result right after it, also when nobody answered its question."""
    out = []
    for n, m in enumerate(messages):
        out.append(m)
        if m.type == "ai":
            results = takewhile(lambda x: x.type == "tool", messages[n + 1 :])  # only the ones next to it
            done = {r.tool_call_id for r in results}
            for call in [*m.tool_calls, *m.invalid_tool_calls]:
                if (call["id"] or "") not in done:
                    out.append(ToolMessage(NO_REPLY, tool_call_id=call["id"] or ""))
    return out


def call_model(state: State, runtime: Runtime[Context]) -> dict[str, Any]:
    context = runtime.context or Context()  # None when the caller sends no context
    model = load_model(context.model).bind_tools(TOOLS)
    prompt = SystemMessage(context.system_prompt)
    return {"messages": [model.invoke([prompt, *close_open_calls(state["messages"])])]}
