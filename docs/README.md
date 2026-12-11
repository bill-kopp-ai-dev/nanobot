# Percival documentation

This checkout is the private Percival tree. The product is Percival. The command you run is `nanobot`, the import is `nanobot`, and local state is `~/.percival` (in a container, `/home/nanobot/.percival`). Package metadata is `percival-ai` 0.2.1, the Percival launch version. That metadata is not a published Percival release. On 2026-12-06 the operator set that name and the default directory. That request replaces the 2026-12-03 refusal of the default name. Automatic copy of a live `~/.nanobot` tree stays forbidden. Previous data stays there until an explicit operator migration. The image target is `linux/amd64` on Debian stable slim. Linux is the supported platform.

The pages below describe this tree. The command remains `nanobot`. Where a page still shows a macOS or Windows command, that path is inherited code and is not a supported platform. These pages do not authorize a tag, a public repository, a registry push, or a deployment. Identity and release status are in the [project README](../README.md) and [project governance](./percival-governance.md). Runtime boundaries are in the [runtime contract](./agent-runtime-contract.md).

Use these docs to get a working agent first, then open the next section only when you need that capability. Each task page targets one outcome. Reference pages hold the complete option tables.

[nanobot.wiki](https://nanobot.wiki/docs/latest/getting-started/nanobot-overview) documents HKUDS/nanobot. It is not the manual for this tree.

The recommended first-run path in this checkout is:

1. Install from this checkout, as described in the [project README](../README.md).
2. Run `nanobot webui`.
3. Configure a provider and model in **Settings → Models**.
4. Send `Hello!` before configuring anything else.

The WebUI handles the initial provider, model, and local browser settings. On SSH or a headless machine, `nanobot onboard --wizard` remains available. After the WebUI opens, use **Settings** for models and built-in capabilities, **Settings → Channels** for chat apps, and **Apps** for Agent Plugins, CLI Apps, and MCP integrations.

The beginner walkthrough and the quick-start page still print the HKUDS/nanobot PyPI installer. Skip those install blocks. The model, status, and WebUI steps on those pages apply after the install in the project README.

## Start

| Your situation | Read this | You are done when... |
|---|---|---|
| Terminals, Python, or API keys are new to you | [Beginner walkthrough](./start/start-without-technical-background.md) | The browser can send `Hello!` and receive a reply |
| You are comfortable running commands | [Install and Quick Start](./start/quick-start.md) | `nanobot status` is healthy and the WebUI or CLI can get one reply |
| Something already failed | [Troubleshooting](./start/troubleshooting.md) | You have isolated the problem to install, config, model, gateway, channel, or tool access |

## Use

| Goal | Page |
|---|---|
| Learn the browser workbench | [WebUI](./use/webui.md) |
| Understand and manage long-term memory | [Memory](./use/memory.md) |
| Schedule work or create a local trigger | [Automations](./use/automations.md) |
| Generate images | [Image generation](./use/image-generation.md) |
| Run separate bots or workspaces | [Multiple instances](./use/multiple-instances.md) |
| Connect to a Percival instance on another Linux machine | [Remote instances](./use/remote-instances.md) |
| Join an external agent community | [Agent social networks](./use/agent-social-network.md) |
| Connect a chat app | [Chat apps](./use/chat-apps.md) |

Use **Settings → Channels** in the WebUI for guided setup. These guides explain the account, bot, token, permission, and test-message steps on each platform.

| Platform | Guide |
|---|---|
| Telegram | [Telegram](./use/channels/telegram.md) |
| Discord | [Discord](./use/channels/discord.md) |
| Slack | [Slack](./use/channels/slack.md) |
| Feishu | [Feishu](./use/channels/feishu.md) |
| WhatsApp | [WhatsApp](./use/channels/whatsapp.md) |
| WeChat | [WeChat](./use/channels/wechat.md) |
| QQ | [QQ](./use/channels/qq.md) |
| Email | [Email](./use/channels/email.md) |
| Mattermost | [Mattermost](./use/channels/mattermost.md) |
| Linear | [Linear](./use/channels/linear.md) |

## Configure

| Goal | Page |
|---|---|
| Config, workspace, gateway, sessions, tools, and memory in plain language | [Concepts](./configure/concepts.md) |
| Every configuration field and default | [Configuration](./configure/configuration.md) |
| Provider and model matching | [Providers and models](./configure/providers.md) |
| Choose a hosted, OAuth, company, or local model | [Provider cookbook](./configure/provider-cookbook.md) |
| Add an MCP tool server | [MCP tools](./configure/mcp-tools.md) |
| Enable web search | [Web search](./configure/web-search.md) |
| Add model fallbacks | [Model fallback](./configure/model-fallback.md) |
| Add an OpenAI-compatible provider | [OpenAI-compatible provider](./configure/openai-compatible-provider.md) |
| Improve Ollama tool prompt-cache reuse | [Ollama prompt cache](./configure/ollama-prompt-cache.md) |
| Add Langfuse tracing | [Langfuse](./configure/langfuse.md) |
| Secure local tools | [Local tools](./configure/local-tools.md) |

Configuration examples are usually snippets to merge into `~/.percival/config.json`, not complete replacement files. The docs use camelCase because nanobot writes config that way. Keep real API keys, bot tokens, and passwords out of issues and public logs.

## Operate

| Need | Read |
|---|---|
| Run the gateway on Linux | [Deployment](./operate/deployment.md) |
| Commands and flags | [CLI reference](./operate/cli-reference.md) |
| In-chat slash commands | [In-chat commands](./operate/chat-commands.md) |

## Extend

These pages explain implementation and extension points. You do not need them to install or operate Percival.

| Goal | Read |
|---|---|
| Call nanobot from Python | [Python SDK](./extend/python-sdk.md) |
| Expose `/v1/chat/completions` | [OpenAI-compatible API](./extend/openai-api.md) |
| WebSocket authentication and wire protocol | [WebSocket](./extend/websocket.md) |
| Understand source ownership and runtime flow | [Architecture](./extend/architecture.md) |
| Set up a development environment | [Development](./extend/development.md) and [CONTRIBUTING.md](../CONTRIBUTING.md) |
| Add a channel package | [Channel package guide](./extend/channel-package-guide.md) |
| Runtime self-inspection and tuning | [My Tool](./extend/my-tool.md) |
| Build the WebUI source | [WebUI development](../webui/README.md) |

If a command or screen no longer matches these docs, write to `bill.kopp.dev@gmail.com` with the commit you are running, the operating system, and the page that needs correction. GitHub issues are disabled on this private repository. Do not open an HKUDS/nanobot issue for a Percival correction.
