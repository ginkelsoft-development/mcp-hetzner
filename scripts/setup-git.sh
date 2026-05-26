#!/usr/bin/env bash
# One-shot setup script: clean up any half-initialised .git, init fresh,
# create main + develop branches, set the GitHub remote, and push both.
#
# Run from the repo root:
#     bash scripts/setup-git.sh
#
# Prerequisites:
# - You have created an EMPTY repo at https://github.com/ginkelsoft-development/mcp-hetzner
#   (no README, no .gitignore, no license — they are all already in this folder)
# - You can authenticate to GitHub (gh CLI, SSH key, or HTTPS PAT).

set -euo pipefail

REMOTE_URL="${REMOTE_URL:-https://github.com/ginkelsoft-development/mcp-hetzner.git}"

cd "$(dirname "$0")/.."
REPO_ROOT="$(pwd)"
echo ">> Repo root: $REPO_ROOT"

# 1. Clean any partial .git from a previous attempt
if [ -d ".git" ]; then
    echo ">> Removing existing .git directory"
    rm -rf .git
fi

# 2. Drop tooling caches that don't belong in version control
rm -rf .ruff_cache .mypy_cache .pytest_cache __pycache__ src/**/__pycache__ 2>/dev/null || true

# 3. Init fresh on main
echo ">> git init (main)"
git init -q -b main

# 4. Sanity: stage and commit everything
git add -A
echo ">> Files staged:"
git status --short

git commit -q -m "Initial commit: Hetzner MCP server

Model Context Protocol server exposing the Hetzner Cloud, DNS and
Storage Box APIs as MCP tools. 137 tools across three namespaces
(cloud_*, dns_*, sb_*), with both stdio and streamable HTTP transports."

echo ">> Initial commit on main:"
git log --oneline -n 1

# 5. Create develop branch off main
git branch develop
echo ">> Local branches:"
git branch

# 6. Wire up remote
git remote add origin "$REMOTE_URL"
echo ">> Remote:"
git remote -v

# 7. Push both branches
echo ">> Pushing main"
git push -u origin main

echo ">> Pushing develop"
git push -u origin develop

# 8. (Optional) tag v0.1.0
read -r -p ">> Tag this commit as v0.1.0 and push the tag? [y/N] " ans
if [[ "$ans" == "y" || "$ans" == "Y" ]]; then
    git tag -a v0.1.0 -m "v0.1.0 — initial release"
    git push origin v0.1.0
    echo ">> Tag v0.1.0 pushed."
fi

echo ""
echo "Done. Next steps:"
echo "  - On GitHub, set 'develop' as the default branch (Settings → Branches)."
echo "  - Add topics: mcp, mcp-server, hetzner, hetzner-cloud, hetzner-dns,"
echo "    storage-box, python (Settings → General → Topics)."
echo "  - Optionally enable branch protection on main (require PRs from develop)."
