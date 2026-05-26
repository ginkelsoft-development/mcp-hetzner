# mcp-hetzner

[![CI](https://img.shields.io/github/actions/workflow/status/ginkelsoft-development/mcp-hetzner/ci.yml?branch=main&label=tests&logo=githubactions&logoColor=white)](https://github.com/ginkelsoft-development/mcp-hetzner/actions/workflows/ci.yml)
[![PyPI version](https://img.shields.io/pypi/v/hetzner-mcp?logo=pypi&logoColor=white&label=pypi)](https://pypi.org/project/hetzner-mcp/)
[![PyPI downloads](https://img.shields.io/pypi/dm/hetzner-mcp?logo=pypi&logoColor=white&label=downloads)](https://pypi.org/project/hetzner-mcp/)
[![License: MIT](https://img.shields.io/github/license/ginkelsoft-development/mcp-hetzner?color=yellow)](LICENSE)
[![Python](https://img.shields.io/pypi/pyversions/hetzner-mcp?logo=python&logoColor=white)](https://www.python.org/downloads/)
[![MCP](https://img.shields.io/badge/MCP-1.2+-8A2BE2)](https://modelcontextprotocol.io)
[![Hetzner APIs](https://img.shields.io/badge/Hetzner-Cloud%20%7C%20DNS%20%7C%20Storage%20Box-D50C2D?logo=hetzner&logoColor=white)](https://docs.hetzner.cloud/)
[![Transport](https://img.shields.io/badge/transport-stdio%20%7C%20HTTP-1f6feb)](#use-it-in-an-mcp-compatible-host)
[![Tools](https://img.shields.io/badge/tools-137-success)](#tool-naming)
[![Ruff](https://img.shields.io/badge/code%20style-ruff-FCC21B?logo=ruff&logoColor=black)](https://github.com/astral-sh/ruff)
[![GitHub stars](https://img.shields.io/github/stars/ginkelsoft-development/mcp-hetzner?style=flat&logo=github)](https://github.com/ginkelsoft-development/mcp-hetzner/stargazers)
[![GitHub issues](https://img.shields.io/github/issues/ginkelsoft-development/mcp-hetzner?logo=github)](https://github.com/ginkelsoft-development/mcp-hetzner/issues)
[![Last commit](https://img.shields.io/github/last-commit/ginkelsoft-development/mcp-hetzner?logo=git&logoColor=white)](https://github.com/ginkelsoft-development/mcp-hetzner/commits/main)

A [Model Context Protocol](https://modelcontextprotocol.io) server that exposes
the **Hetzner Cloud**, **Hetzner DNS** and **Storage Box** APIs as MCP tools,
so any MCP-aware agent can manage your Hetzner infrastructure conversationally.

- **Cloud API** — full CRUD for servers, volumes, networks, firewalls, load
  balancers, floating IPs, primary IPs, SSH keys, images, ISOs, placement
  groups, TLS certificates, plus server actions (power on/off, reboot,
  rescue, rebuild, snapshot, resize, …).
- **DNS API** — full CRUD for zones, records (incl. bulk create/update),
  primary servers, zone-file import/export and validation.
- **Storage Box API** — full CRUD for Storage Boxes, sub-accounts, snapshots,
  snapshot plans, and box/sub-account actions (password reset, access
  settings, type change, snapshot rollback).
- **Transports** — both **stdio** and **streamable HTTP** are supported.

**137 tools** in total, registered under three clear namespace prefixes:
`cloud_*`, `dns_*`, `sb_*`.

> ⚠️ **Disclaimer**: This is an independent open-source project. It is **not
> affiliated with, endorsed by, or sponsored by Hetzner Online GmbH**. "Hetzner"
> is a trademark of Hetzner Online GmbH and is used here in a purely
> descriptive sense.

## Install

Python 3.10+ required. Pick whichever install method matches your workflow —
they all expose the same `hetzner-mcp` command.

### Option A — pipx (recommended for end users)

```bash
pipx install hetzner-mcp
```

Pipx installs the package in an isolated environment and adds `hetzner-mcp`
to your `$PATH`. Upgrading later: `pipx upgrade hetzner-mcp`.

### Option B — uvx (no install, run on demand)

```bash
uvx hetzner-mcp --list-tools
```

[`uvx`](https://docs.astral.sh/uv/) downloads the package into a disposable
environment and runs it. Many MCP host applications can use `uvx` as the
`command` directly, so users never have to install anything explicitly.

### Option C — pip in a virtualenv

```bash
python -m venv .venv
source .venv/bin/activate
pip install hetzner-mcp
```

### Option D — from source (for contributors)

```bash
git clone https://github.com/ginkelsoft-development/mcp-hetzner.git
cd mcp-hetzner
pip install -e .
```

### Smoke test (no tokens needed)

```bash
hetzner-mcp --list-tools | python -c "import json,sys; print(len(json.load(sys.stdin)),'tools')"
# -> 137 tools
```

## Tokens

The three Hetzner APIs each use their own token:

| Variable        | Where to create it                                                          |
| --------------- | --------------------------------------------------------------------------- |
| `HCLOUD_TOKEN`  | https://console.hetzner.cloud → your project → Security → API Tokens        |
| `HDNS_TOKEN`    | https://dns.hetzner.com/settings/api-token                                   |
| `HETZNER_TOKEN` | https://console.hetzner.com → API Tokens (for Storage Boxes)                |

Copy `.env.example` to `.env` and fill in whichever you need. You can run the
server with only the tokens you have — calls to unconfigured APIs return a
structured 401 error instead of crashing.

## Use it in an MCP-compatible host

Every MCP-compatible host application accepts the same stdio-server block.
Drop the snippet below into the host's MCP-server config and you're done.

### The universal config block

```json
{
  "mcpServers": {
    "hetzner": {
      "command": "hetzner-mcp",
      "env": {
        "HCLOUD_TOKEN": "...",
        "HDNS_TOKEN": "...",
        "HETZNER_TOKEN": "..."
      }
    }
  }
}
```

If you prefer no install at all, swap `command` for `uvx`:

```json
{
  "mcpServers": {
    "hetzner": {
      "command": "uvx",
      "args": ["hetzner-mcp"],
      "env": {
        "HCLOUD_TOKEN": "...",
        "HDNS_TOKEN": "...",
        "HETZNER_TOKEN": "..."
      }
    }
  }
}
```

### Where each host stores its config

| Host                                       | Config location                                                               | Transport      |
| ------------------------------------------ | ----------------------------------------------------------------------------- | -------------- |
| Cursor                                     | Settings → Cursor Settings → MCP → "Add new MCP server"                       | stdio or HTTP  |
| Cline (VS Code)                            | Cline extension → "MCP Servers" panel                                         | stdio          |
| Continue (VS Code / JetBrains)             | `~/.continue/config.json` → `experimental.modelContextProtocolServer`         | stdio          |
| Zed                                        | `~/.config/zed/settings.json` → `context_servers`                             | stdio          |
| Cody                                       | Settings → Cody → MCP servers                                                 | stdio          |
| Other desktop AI chat apps (macOS/Windows) | Their MCP / connector settings — see the app's own docs                       | stdio          |
| Web-based AI chat apps                     | Their "custom connectors" / remote MCP settings                               | **HTTP only**  |
| Custom Python/TypeScript agent (MCP SDK)   | Whatever your client passes to `StdioServerParameters` / equivalent           | stdio or HTTP  |

After saving the config, restart the host application. Most hosts surface a
tool/plug icon in the chat interface when the server has connected
successfully. You can confirm tool registration with a simple prompt such as:

> "Run `hetzner_health` and tell me which tokens are configured."

### Tip: absolute paths if `hetzner-mcp` isn't on the host's `PATH`

GUI applications often don't inherit your shell's `PATH`. If you see a
"command not found" error in the host's logs, replace `"hetzner-mcp"` with
the full path returned by `which hetzner-mcp`. Or use the explicit Python
form:

```json
{
  "mcpServers": {
    "hetzner": {
      "command": "/full/path/to/python",
      "args": ["-m", "hetzner_mcp"],
      "env": { "HCLOUD_TOKEN": "...", "HDNS_TOKEN": "...", "HETZNER_TOKEN": "..." }
    }
  }
}
```

## Run as HTTP (remote / shared)

Use this when you want a single shared deployment instead of installing the
server on each user's machine — for example to plug it into a web-based AI
host that only accepts remote MCP servers via custom connectors.

```bash
hetzner-mcp --http --host 0.0.0.0 --port 8765
```

The streamable-HTTP endpoint is mounted at `/mcp`. Point an MCP-aware client
at `http://your-host:8765/mcp`.

> 🔒 **Don't expose this endpoint to the public internet without a reverse
> proxy that enforces authentication and TLS.** The MCP server itself has
> no auth layer — anyone who can reach the port can use your tokens.

A minimal hardening checklist before going public:

1. Put the server behind a reverse proxy (Caddy, nginx, Traefik) with TLS.
2. Require authentication at the proxy level (Basic auth, OAuth proxy,
   Cloudflare Access, Tailscale serve, etc.).
3. Allow-list the IP ranges your host actually calls from, where possible.
4. Use Hetzner API tokens scoped to read-only or to a specific project.

## Tool naming

Tools are prefixed by API so it's always obvious which surface they touch:

- `cloud_*` — Hetzner Cloud (servers, volumes, networks, …) — 91 tools
- `dns_*` — Hetzner DNS (zones, records, …) — 20 tools
- `sb_*` — Storage Box (storage boxes, sub-accounts, snapshots, …) — 25 tools
- `hetzner_health` — reports which tokens are configured (no network call)

Run `hetzner-mcp --list-tools` for the full list with one-line descriptions.

## Quick examples

> "Spin up a cx22 in fsn1 with my SSH key, then add an A record for
> `staging.example.com` pointing at it."
>
> Calls: `cloud_list_ssh_keys` → `cloud_create_server` → `dns_list_zones` → `dns_create_record`.

> "Show me everything that's running, grouped by location."
>
> Calls: `cloud_list_servers`, `cloud_list_volumes`, `cloud_list_load_balancers`, `sb_list_storage_boxes`.

> "Resize storage-box 12345 from bx11 to bx21 — take a snapshot first."
>
> Calls: `sb_create_snapshot` → `sb_change_storage_box_type`.

## Safety notes

This server is **fully read/write** by default. Destructive tools
(`cloud_delete_server`, `sb_delete_storage_box`, `dns_delete_zone`, …) will
happily wipe resources if asked. For a safer setup, provision tokens with the
narrowest permission scope the API supports (Cloud and DNS tokens both
support read-only scopes).

## Branch model

- `main` — stable, what's published as releases.
- `develop` — active development; PRs target this branch.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the full workflow.

## Development

```bash
pip install -e ".[dev]"
ruff check src
hetzner-mcp --list-tools
```

## License

[MIT](LICENSE) — © 2026 Ginkelsoft Development.
