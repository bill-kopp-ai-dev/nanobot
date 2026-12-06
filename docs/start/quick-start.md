# Install and Quick Start

> **Percival checkout.** Install from the [project README](../../README.md). The curl and PowerShell blocks on this page download HKUDS/nanobot from PyPI. Linux is the supported platform. After that install, the model, `nanobot webui`, and `nanobot status` steps below apply to this tree.

This guide has one goal: get a normal reply in your browser. Do not add chat apps, MCP servers, fallback models, or deployment until this path works.

If terminals, Python, or API keys are unfamiliar, use the [beginner walkthrough](start-without-technical-background.md), which explains each term and screen.

The screens below describe this checkout. [nanobot.wiki](https://nanobot.wiki/docs/latest/getting-started/nanobot-overview) documents HKUDS/nanobot.

## What You Need

- Python 3.11 or newer.
- Access to one supported AI provider, company endpoint, or local model server.
- The credential, endpoint URL, and model ID required by that service. Local providers such as Ollama may not require a key.

Git and [Bun](https://bun.sh/) are required for this source checkout. Bun runs `tui/` and rebuilds stale WebUI assets. Linux is the supported platform. See the [terminal requirements](../operate/cli-reference.md#agent-cli) for the flags this tree accepts.

## 1. Install

Install from the [project README](../../README.md). The blocks below download HKUDS/nanobot from PyPI. They are kept so the difference from this checkout stays visible.

**macOS / Linux**

```bash
curl -fsSL https://raw.githubusercontent.com/HKUDS/nanobot/main/scripts/install.sh | sh
```

**Windows PowerShell**

```powershell
irm https://raw.githubusercontent.com/HKUDS/nanobot/main/scripts/install.ps1 | iex
```

The installer chooses an active virtual environment, `uv`, `pipx`, or a managed environment under `~/.nanobot/venv`. It installs the stable PyPI release. At the end it prints the exact command it used to run nanobot; if `nanobot` is not on `PATH`, reuse that full command in the examples below.

If you prefer to inspect the scripts first, open [`install.sh`](../../scripts/install.sh) or [`install.ps1`](../../scripts/install.ps1).

## 2. Configure Your Model

Run `nanobot webui`. The browser opens the local WebUI. Go to **Settings → Models** and:

1. Choose the provider or endpoint that owns your credential.
2. Enter its API key or base URL when required.
3. Create or select a model preset using a model ID that provider can run.
4. Save the configuration.

The WebUI launcher creates or updates:

| Path | Purpose |
|---|---|
| `~/.percival/config.json` | Provider, model, WebUI, channel, tool, and runtime settings |
| `~/.percival/workspace/` | Memory, skills, automations, and generated files |
| `~/.percival/sessions/<workspace-id>/` | Recent session history stored outside the workspace; the ID remains stable across workspace moves |

These are the default paths for this checkout. An existing `~/.nanobot` tree is not opened or copied. Previous data stays there until an explicit operator migration.

On SSH or a headless machine, use the terminal setup path:

```bash
nanobot onboard --wizard
```

## 3. Check the Setup

```bash
nanobot status
```

You want:

- a check mark for **Config** and **Workspace**;
- the model or preset you selected;
- a configured state for the provider used by that model.

Most other providers can say `not set`. This command validates local setup but does not call the model.

## 4. Get the First Reply

If the installer-started WebUI is no longer running, run `nanobot webui` again. Leave that launcher open; the first-run WebUI is bound to localhost, so other devices on your network cannot reach it.

Send:

```text
Hello!
```

Any normal assistant answer is success. It proves that nanobot can load the config, reach the selected model, use the workspace, and serve the browser UI.

Interactive WebUI and TUI launchers share one on-demand gateway. Closing one launcher leaves it running for the others; closing the last launcher stops it. If you prefer a persistent background process, press `Ctrl+C`, then run:

```bash
nanobot gateway --background
nanobot gateway status
```

Use `nanobot gateway logs`, `restart`, and `stop` to manage that background gateway.

## Terminal-Only Check

If you do not want the browser or need to isolate a WebUI problem, send one message directly:

```bash
nanobot -m "Hello!"
```

Then start an interactive terminal chat with:

```bash
nanobot
```

In interactive mode, `Enter` sends and `Shift+Enter` inserts a newline (`Ctrl+J` is the
universal fallback). While nanobot is working, `Enter` sends immediately, `Tab` waits until the
current response is finished, and `Option+Up` on macOS (`Alt+Up` on Windows/Linux) edits the
latest waiting message. Exit
with `exit`, `/exit`, `:q`, or `Ctrl+D`.

## Choose One Next Step

After the first reply works, add one capability and test again:

| Goal | Recommended path |
|---|---|
| Learn sessions, workspaces, tools, and access modes | [WebUI guide](../use/webui.md) |
| Connect a chat platform | Open **Settings → Channels**, then use [Chat Apps](../use/chat-apps.md) for platform prerequisites |
| Change or add a model | Open **Settings → Models**; use the [Provider Cookbook](../configure/provider-cookbook.md) for a recipe |
| Add web search, voice, or image generation | Use the matching WebUI Settings page, then consult [Configuration](../configure/configuration.md) for advanced fields |
| Add an App or MCP integration | Open **Apps** or follow [Configure MCP Tools](../configure/mcp-tools.md) |
| Schedule agent work | Read [Automations](../use/automations.md) |
| Run continuously or remotely | Read [Deployment](../operate/deployment.md) |
| Integrate from code | Use the [Python SDK](../extend/python-sdk.md) or [OpenAI-Compatible API](../extend/openai-api.md) |

## Other Install Methods

These commands install HKUDS/nanobot from PyPI or from `github.com/HKUDS/nanobot`. Percival comes from the [project README](../../README.md). Continue at [Configure Your Model](#2-configure-your-model) after that install.

**uv**

```bash
uv tool install nanobot-ai
nanobot webui
```

**pip in a virtual environment**

```bash
python -m pip install nanobot-ai
nanobot webui
```

If pip reports `externally-managed-environment`, use the recommended installer, `uv tool install nanobot-ai`, `pipx install nanobot-ai`, or create a virtual environment. Do not force a system-wide install.

**HKUDS source checkout**

The clone below is the upstream repository, not this Percival tree:

```bash
git clone https://github.com/HKUDS/nanobot.git
```

For those upstream installs, if the shell cannot find `nanobot`, use the runner that owns the installation. Common forms are:

```bash
uv tool run --from nanobot-ai nanobot --version
pipx run --spec nanobot-ai nanobot --version
~/.nanobot/venv/bin/python -m nanobot --version
```

On Windows, the managed-environment form is `& "$HOME\.nanobot\venv\Scripts\python.exe" -m nanobot --version`. Replace `--version` with `webui`, `onboard --wizard`, or any other arguments you need. Use plain `python -m nanobot` only when that Python executable belongs to the environment where nanobot was installed.

## Manual Configuration Fallback

Use this only when the wizard is unavailable or you intentionally manage JSON. First run `nanobot onboard`, then merge a provider and a named model preset into `~/.percival/config.json`.

A generic OpenAI-compatible setup has this shape:

```json
{
  "providers": {
    "custom": {
      "apiKey": "${PROVIDER_API_KEY}",
      "apiBase": "https://api.example.com/v1"
    }
  },
  "modelPresets": {
    "primary": {
      "provider": "custom",
      "model": "model-id-from-your-provider"
    }
  },
  "agents": {
    "defaults": {
      "modelPreset": "primary"
    }
  }
}
```

Replace the provider, endpoint, and model together. Do not pair a credential from one service with a model ID from another. See [Provider Cookbook](../configure/provider-cookbook.md) for hosted, OAuth, company, and local examples, and [Configuration](../configure/configuration.md) for exact fields.

## Updating

For this checkout, update from its own remote and reinstall the editable package:

```bash
git pull --ff-only
python -m pip install -e .
```

An editable install picks up source changes immediately. Run the install again when Python dependencies change. The terminal UI and the WebUI refresh their own assets when launched. Then check `nanobot --version`. Run `nanobot onboard --refresh` to add newly introduced default fields while preserving existing settings.

The commands below upgrade the HKUDS/nanobot package. They do not update Percival:

```bash
curl -fsSL https://raw.githubusercontent.com/HKUDS/nanobot/main/scripts/install.sh | sh
uv tool upgrade nanobot-ai
pipx upgrade nanobot-ai
python -m pip install -U nanobot-ai
```

## If the First Reply Fails

Do not change several settings at once. Start with:

```bash
nanobot --version
nanobot status
nanobot agent -m "Hello!"
```

| Symptom | First check |
|---|---|
| `nanobot: command not found` | Reuse the installer command or method-specific runner described under [Other Install Methods](#other-install-methods) |
| JSON parse error | Check commas and braces; remember that docs examples are usually snippets |
| `401` or invalid API key | Verify the selected provider owns that key and remove accidental spaces |
| Model not found | Use a model ID available from the provider selected in the active preset |
| CLI works but WebUI does not open | Use port `8765`, not gateway health port `18790` |
| WebUI works but a chat app does not | Check **Settings → Channels**, then run `nanobot channels status` |

Continue with the ordered [Troubleshooting guide](troubleshooting.md) if the cause is still unclear.
