# langchain-agent-template

[![Tests](https://github.com/erkin98/langchain-agent-template/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/erkin98/langchain-agent-template/actions/workflows/test.yml)

A [Copier](https://copier.readthedocs.io) template for LangChain + LangGraph agents in Python.

## Use

You need [uv](https://docs.astral.sh/uv/) and Git.

```bash
uvx copier copy https://github.com/erkin98/langchain-agent-template my-agent
```

It asks a few questions and creates the project. The project's own README says how to run it.

## Questions

| Question | Choices |
|-|-|
| Kind of agent | simple agent with tools, or agent that asks before it saves |
| Model provider | OpenAI, Anthropic, Google Gemini |
| Licence | MIT, Apache 2.0, none |
| Files for AI coding tools | yes, no |
| Name, description, author, repository | text |

## What you get

- An agent that runs at once, also without a key (`MODEL=fake`)
- A terminal chat and a server (`langgraph dev`)
- Tests, type checks and a GitHub workflow

![The files of a new project as a tree, what each file does, how to run it, and the graph of both kinds of agent.](docs/structure.svg)

## Update a project

Commit your work first, then:

```bash
uvx copier update
```

Your changes are merged with the new version. A file that the new version or a new answer no longer has is deleted,
also when you changed it. So look at `git status` afterwards for conflicts and deleted files.

## Licence

[MIT](LICENSE)
