# Contributing to mcp-hetzner

Thanks for taking the time to contribute! This document covers the basics
of how to propose changes.

## Branch model

This repository uses a simple two-branch flow:

- **`main`** — stable. Every commit on `main` corresponds to (or is on its
  way to) a published release. Direct pushes are discouraged; changes
  arrive via PRs from `develop`.
- **`develop`** — integration branch for ongoing work. Feature and
  bugfix branches are cut from `develop` and merged back into it.

So the lifecycle of a change is:

```
feature/my-change  ──►  develop  ──►  main  ──►  tag v0.x.y  ──►  release
```

## Getting started

1. Fork the repo and clone your fork.
2. Set up the dev environment:

   ```bash
   python -m venv .venv
   source .venv/bin/activate     # Windows: .venv\Scripts\activate
   pip install -e ".[dev]"
   ```

3. Branch from `develop`:

   ```bash
   git checkout develop
   git pull origin develop
   git checkout -b feature/short-description
   ```

## Before opening a PR

Run these locally — CI runs them too, but it's faster to catch issues
before pushing:

```bash
ruff check src                                 # lint
python -m py_compile src/hetzner_mcp/*.py      # syntax
hetzner-mcp --list-tools                       # tool registration smoke test
```

## Pull request guidelines

- **Target `develop`**, not `main`.
- One logical change per PR. Refactors and feature work in the same PR
  make review harder than it needs to be.
- Add or update tool docstrings — they become the MCP tool descriptions
  agents see, so clarity matters.
- If you add a new Hetzner API resource, register it in `server.py` under
  the right `_bind_*` section so it actually shows up in `--list-tools`.
- For breaking changes (renamed tools, changed parameter names), call it
  out explicitly in the PR description so it can be flagged in the
  release notes.

## Adding a new tool

A new tool is three steps:

1. Add the async function to the appropriate module (`cloud.py`, `dns.py`,
   or `storage_box.py`). Keep the signature kwargs-only and write a
   one-line docstring — that's what becomes the tool description.
2. Register it in `server.py` via the matching `_bind_*` helper.
3. Verify it shows up: `hetzner-mcp --list-tools | grep your_tool_name`.

## Reporting bugs

Open an issue with:

- What you tried (the Hetzner API endpoint or MCP tool called).
- What you expected to happen.
- What actually happened (full error message + stack trace if any).
- Your environment: Python version, OS, `pip show hetzner-mcp`.

Don't include API tokens in issues — redact them.

## Security issues

See [SECURITY.md](SECURITY.md) — do not open a public issue for
vulnerabilities.

## Code of conduct

Be respectful. Disagreement on technical decisions is fine; personal
attacks aren't.
