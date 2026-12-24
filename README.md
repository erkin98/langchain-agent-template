# LangChain + LangGraph agent, a Copier template

[![Tests](https://github.com/erkin98/langchain-agent-template/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/erkin98/langchain-agent-template/actions/workflows/test.yml)
[![Licence: MIT](https://img.shields.io/badge/licence-MIT-blue)](LICENSE)

Answer a few questions and get a small text agent that runs at once, with tests that pass and no key needed.
Later, `copier update` brings the improvements of this template into your project.

## Start

You need [uv](https://docs.astral.sh/uv/) and Git.

    uv tool install copier
    copier copy gh:erkin98/langchain-agent-template my-agent

Then try your agent:

    cd my-agent
    uv sync
    MODEL=fake uv run python -m agent.cli

`MODEL=fake` is a small stand-in for a real model. The README of your new project says how to use a real one.

## The questions

    What do you want to build?
      » Simple agent with tools
        Agent that asks before it saves
    Name of your project                       My assistant
    What it does, in one line                  A small text agent that can use tools.
    Your name                                  (can be empty)
    Your email address                         (can be empty, asked only after a name)
    Model provider
      » OpenAI
        Anthropic
        Google Gemini
    Web address of its Git repository          (can be empty)
    Licence of your new project
      » MIT
        Apache 2.0
        No licence
    Add files that help AI coding tools?       Yes

The last question is about `AGENTS.md`, `CLAUDE.md` and `.claude/`.

## The two kinds

- **Simple agent with tools**: made with LangChain's `create_agent`. It has two small example tools; put your own in
  their place. A tool that fails does not end the conversation.
- **Agent that asks before it saves**: a LangGraph graph that keeps short notes. It saves nothing without your yes, and
  the tests prove it.

Both remember the conversation in the terminal, and both run as a server with `langgraph dev`.

## What you get

    my-agent/
      src/agent/
        graph.py            the agent
        cli.py              the terminal
        configuration.py    the settings
        fake.py             the model that needs no key
        prompts/            what the model is told
        tools/              what the model can call
        memory/             what is remembered
      tests/                they need no key and no network
      langgraph.json        for langgraph dev
      .env.example          the settings you can fill in
      .github/workflows/    the same checks on GitHub

The simple agent also has `middleware.py`: what happens when a tool fails. The agent that asks also has `nodes/`,
`edges.py` and `state.py`: the steps of the graph.

## Update a project

In your project, with everything committed:

    copier update
    git status
    uv sync

Copier asks the questions again, with your answers filled in. It keeps your changes. Look for conflict marks and
deleted files in `git status`: Copier reports no error for either. If you choose the other kind, the files that only
the old kind has are deleted, and your changes in them too.

## Licence

[MIT](LICENSE). A new project contains code of this template, so it gets a `THIRD_PARTY_NOTICES.md` with this
licence: keep that file. Your own code is yours, under the licence you choose in the questions.
