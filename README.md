# Percival

<p align="center">
  <img src="docs/brand/og.jpg" width="880" alt="Percival. A grey cat rests on a server inside an amber ring. The line reads: Your knowledge. Your AI. Your way.">
</p>

<p align="center">
  <strong>Your knowledge. Your AI. Your way.</strong><br>
  A personal, private AI agent from Positronic Bean Labs.
</p>

<p align="center">
  <a href="./docs/percival-governance.md"><img alt="Status: private development" src="https://img.shields.io/badge/status-private%20development-0B1324?style=flat-square"></a>
  &nbsp;
  <a href="#where-it-runs"><img alt="Platform: Linux" src="https://img.shields.io/badge/platform-Linux-1D4ED8?style=flat-square"></a>
  &nbsp;
  <a href="./LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-9A3412?style=flat-square"></a>
  &nbsp;
  <a href="./docs/percival-governance.md"><img alt="Public release: January 2027 forecast" src="https://img.shields.io/badge/public%20release-January%202027%20forecast-0B1324?style=flat-square"></a>
</p>

Percival is built to do more than answer a question. It keeps context you can return to, uses tools you authorize, and leaves the result for you to review.

This repository is the private development tree. There is no published Percival release and no public download. The current forecast for the public release is January 2027. Until that release exists, install and run Percival from this checkout.

<p align="center">
  <a href="#what-percival-does">What it does</a>
  &nbsp;·&nbsp;
  <a href="#interface">Interface</a>
  &nbsp;·&nbsp;
  <a href="#where-it-runs">Where it runs</a>
  &nbsp;·&nbsp;
  <a href="#install-from-this-checkout">Install</a>
  &nbsp;·&nbsp;
  <a href="#quick-start">Quick start</a>
  &nbsp;·&nbsp;
  <a href="#guides">Guides</a>
</p>

## What Percival does

An AI agent can talk with you and can also carry out steps of a task, inside limits you set. Percival is designed as a personal agent: it can retain information for later and use authorized tools to help finish work. You define the task. Percival coordinates it. You review the outcome before you continue.

**Percival Knowledge** is the memory. It organizes notes, sources, and reference material, shows connections among them, and retrieves context according to the version and the settings of the installation. It is not a perfect or unlimited memory.

**Positronic Apps** are the capabilities. They combine MCP servers and Workflow Skills. An MCP server gives Percival access to a tool or a source you authorize. A Workflow Skill describes the steps and the criteria for a task. A listing of servers, skills, or chat channels shows what the installation offers. It does not, by itself, prove that every entry is connected or that every skill succeeds.

<table>
  <tr>
    <td align="center" width="25%">
      <img src="docs/brand/use-research.png" width="132" alt="Illustration of papers under a magnifying glass."><br>
      <b>Research and study</b>
    </td>
    <td align="center" width="25%">
      <img src="docs/brand/use-analyze.png" width="132" alt="Illustration of a chart on a screen."><br>
      <b>Analyze and build</b>
    </td>
    <td align="center" width="25%">
      <img src="docs/brand/use-organize.png" width="132" alt="Illustration of a checklist on a calendar page."><br>
      <b>Organize work</b>
    </td>
    <td align="center" width="25%">
      <img src="docs/brand/use-documents.png" width="132" alt="Illustration of pages being assembled into a document."><br>
      <b>Prepare documents</b>
    </td>
  </tr>
</table>

These illustrations suggest kinds of individual work. The tools, the sources, and the results depend on the installation.

## Interface

A working installation can show a conversation where the agent reports steps and calls tools, MCP servers you install and authorize, skills you enable, chat channels you choose to connect, scheduled automations, and a knowledge graph.

These screens are from a working installation of this tree. A screen shows that installation's interface. It is not a public release, a security audit, or proof that every visible control is ready.

<table>
  <tr>
    <td width="50%" align="center" valign="top">
      <img src="docs/brand/ui-workbench.png" alt="Percival workbench. The prompt asks: What are we building today?"><br>
      <b>Workbench</b>
    </td>
    <td width="50%" align="center" valign="top">
      <img src="docs/brand/ui-mcp.png" alt="MCP containers page in one installation. Several servers, including weather and osm, are marked running and connected."><br>
      <b>MCP servers</b>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top">
      <img src="docs/brand/ui-channels.png" alt="Channels page listing chat integrations, including WebSocket, Email, Slack, and Telegram. Some entries require dependencies."><br>
      <b>Chat channels</b>
    </td>
    <td width="50%" align="center" valign="top">
      <img src="docs/brand/ui-graph.png" alt="Knowledge graph from one installation, with colored communities listed beside the canvas."><br>
      <b>Knowledge graph</b>
    </td>
  </tr>
</table>

## Where it runs

Percival runs in an environment you administer: your own computer, or a VPS you control. The browser workbench, the terminal, and connected chat apps share one gateway. That gateway can keep channels and scheduled work running after you close a local client.

Linux is the supported platform. The first Percival images are planned for `linux/amd64` on Debian stable slim. That target does not qualify every Linux distribution, Windows, or macOS.

| Surface | How you open it |
|---|---|
| Browser workbench | `nanobot webui` |
| Terminal | `nanobot` |
| One request, then exit | `nanobot -m "Hello!"` |
| Long-running gateway | `nanobot gateway` or `nanobot gateway --background` |
| Chat apps | [Chat Apps](docs/use/chat-apps.md) |
| Python | [Python SDK](docs/extend/python-sdk.md) |
| Other programs | [OpenAI-compatible API](docs/extend/openai-api.md) |

## Privacy

Your installation holds the agent, its memory, its authorized tools, and its credentials. Choose where that data lives and which providers it may call.

Remote inference sends the request, and the data that request needs, to the provider you select. What that provider retains, who can access it, and how it is protected follow that provider's policies and your configuration. Local inference is available only when the installation is configured for it.

Keep secrets out of the repository. Prefer environment-variable references in config, and read [SECURITY.md](SECURITY.md) before you expose a gateway beyond your own machine.

## Open source

Percival is free to use, and it is intended to remain free of a license fee. The license is the MIT License in [LICENSE](LICENSE). You may study the code, adapt it to your own work, use it inside a company, or incorporate it into a commercial product, under the terms of that license.

A server, a model, or another external service can still cost money. Those charges come from the provider you choose, not from a Percival license.

The public repository has not been created. Development stays in the private repository `bill-kopp-ai-dev/nanobot`. A separate public repository, named `percival`, is planned after the agreed work and release gates are complete. Creating that repository, transferring history, tagging, and publishing a package each require their own approval. The rules are in [project governance](docs/percival-governance.md).

## Names in this checkout

The product is Percival. Several inherited names are still the names the software uses. They are not a second product, and they are not a published Percival package.

| Name | Current value |
|---|---|
| Product | Percival |
| Owner | Positronic Bean Labs, Bill Kopp (`bill.kopp.dev@gmail.com`) |
| Command you run | `nanobot` |
| Python import | `nanobot` |
| Package metadata | `percival-ai` 0.2.0 in `pyproject.toml` |
| Publication | local metadata only; not a published package |
| State directory | `~/.percival` |
| Container state directory | `/home/nanobot/.percival` |

`percival-ai` 0.2.0 is the Percival launch version in local metadata. It does not publish Percival. On 2026-12-06 the operator set that name and the default directory `~/.percival`. That request replaces the 2026-12-03 refusal of the default name. An existing `~/.nanobot` tree is not copied. Previous data stays there until an explicit operator migration. The upstream project [HKUDS/nanobot](https://github.com/HKUDS/nanobot) has its own releases, its own PyPI package `nanobot-ai`, and its own site at `nanobot.wiki`. Do not install that package as Percival. `pip install percival-ai` is not an installer for this checkout. Install Percival from this checkout. Copyright in the inherited work remains with Xubin Ren and the nanobot contributors. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Install from this checkout

You need Linux, Python 3.11 or newer, and Git. [Bun](https://bun.sh/) is required to run the terminal UI from `tui/` and to rebuild WebUI assets from `webui/`.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
nanobot --version
```

If `nanobot` is not on `PATH`, call `.venv/bin/nanobot`.

The contributor environment is in [CONTRIBUTING.md](CONTRIBUTING.md). It installs the `dev` extra, then runs `uv sync --all-extras --dev`, the channel-dependency install, `basedpyright nanobot`, and `ruff check .`.

Pages under `docs/` still show the command `nanobot`. Two of them, [Start Without Technical Background](docs/start/start-without-technical-background.md) and [Install and Quick Start](docs/start/quick-start.md), also still print the HKUDS/nanobot PyPI installer. Use the commands in this section for Percival. For identity, distribution, and release status, this README and [project governance](docs/percival-governance.md) prevail.

## Quick start

Open the browser workbench:

```bash
nanobot webui
```

The launcher creates the config and workspace when they are missing, starts or joins the local gateway, and opens [http://127.0.0.1:8765](http://127.0.0.1:8765). A new install can open before a model is configured. The first-run WebUI binds to localhost.

1. Open **Settings → Models** and choose a provider, a credential, and a model.
2. Start a topic and send `Hello!`.
3. Before project work, choose the workspace and the access mode in the composer.

A normal reply means the provider, the model, the workspace, and the local gateway are working together.

Leave channels and automations running after the local clients exit:

```bash
nanobot gateway --background
nanobot gateway status
nanobot gateway logs
nanobot gateway restart
nanobot gateway stop
```

Finish model setup in the WebUI before you switch the gateway to the background.

To stay in the terminal, run `nanobot`. That client uses the launch directory as its workspace and shares saved conversations with the WebUI. Type `/` for commands. Press `Enter` to send.

For a single check from a script:

```bash
nanobot -m "Hello!"
```

If no model is configured yet, use `nanobot webui` and **Settings → Models** first.

## Guides

Start at the [documentation index](docs/README.md).

| You want to… | Read |
|---|---|
| Install and get one reply | [Install and Quick Start](docs/start/quick-start.md) |
| Learn the browser workbench | [WebUI](docs/use/webui.md) |
| Connect a chat app | [Chat Apps](docs/use/chat-apps.md) |
| Choose a model | [Providers and Models](docs/configure/providers.md) and the [Provider Cookbook](docs/configure/provider-cookbook.md) |
| Change config, MCP, or web tools | [Configuration](docs/configure/configuration.md) |
| Schedule work | [Automations](docs/use/automations.md) |
| Understand memory | [Memory](docs/use/memory.md) |
| Run the gateway under Docker or a Linux service | [Deployment](docs/operate/deployment.md) |
| Read the runtime map | [Architecture](docs/extend/architecture.md) |
| Fix a failure | [Troubleshooting](docs/start/troubleshooting.md) |

## Services

Positronic Bean Labs can adapt Percival for a specific operation. That work is optional and scoped per project:

- connect Percival to systems a team already uses
- install and configure it in an environment the company chooses
- build automations for a particular routine

Write to `positronicbeanlabs@gmail.com`. The company site, `labs.positronicbean.com`, is under development and is not an operational endpoint. Percival itself is designed for individual use. It is not a native multi-user collaboration platform.

## Security and contributing

Report a vulnerability in this tree by email to `bill.kopp.dev@gmail.com`. The process and the operating rules are in [SECURITY.md](SECURITY.md).

Bill Kopp is the owner and the sole decision-maker for Percival. Development on this tree follows [CONTRIBUTING.md](CONTRIBUTING.md), [AGENTS.md](AGENTS.md), and the [upstream intake runbook](RUNBOOK-sync-upstream.md). Percival work stays here. A change goes to HKUDS/nanobot only when it is a separable, generic fix and the operator has approved that disclosure.
