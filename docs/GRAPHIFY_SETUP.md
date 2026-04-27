# Graphify Setup for HireFlow

This repo is set up to use Graphify with Codex for codebase knowledge.

## What was installed

1. `graphifyy` inside the repo virtualenv at `.venv`
2. Graphify Codex instructions in `AGENTS.md`
3. Graphify Codex hook in `.codex/hooks.json`
4. Repo-specific exclusions in `.graphifyignore`

## One-time Codex setup

Add this to `C:\Users\PC-4\.codex\config.toml`:

```toml
[features]
multi_agent = true
```

This allows Graphify to use parallel extraction when you run it through Codex.

## Build the initial graph

From the repo root:

```powershell
.\.venv\Scripts\graphify.exe update .
```

Outputs will be written to `graphify-out/`:

- `graphify-out/GRAPH_REPORT.md`
- `graphify-out/graph.json`
- `graphify-out/graph.html`

## Useful commands

Rebuild code graph after code changes:

```powershell
.\.venv\Scripts\graphify.exe update .
```

Watch the repo and auto-refresh for code changes:

```powershell
.\.venv\Scripts\graphify.exe watch .
```

Ask graph questions after the graph exists:

```powershell
.\.venv\Scripts\graphify.exe query "How do backend routers connect to services?"
.\.venv\Scripts\graphify.exe explain "backend.main"
.\.venv\Scripts\graphify.exe path "backend.main" "backend/services/matching_service.py"
```

## Recommended workflow in Codex

1. Open `graphify-out/GRAPH_REPORT.md` first for architecture questions.
2. Use `query`, `explain`, and `path` for cross-module understanding.
3. Run `update` after meaningful code changes.
4. Use raw file reads only when the graph points you to a specific file or symbol.

## Note

`graphify update .` is AST-only and local for code files. For richer semantic extraction of docs, images, and other non-code artifacts, run Graphify from inside the AI assistant flow that supports `/graphify`.
