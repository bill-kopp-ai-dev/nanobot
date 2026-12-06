# Build a QQ AI Agent with Percival

> **Percival.** This page describes the private Percival checkout. Local metadata is `percival-ai` 0.2.0. The command is `nanobot`, the Python import is `nanobot`, and state stays in `~/.percival` (container `/home/nanobot/.percival`). Linux is the supported platform. Install from the [project README](../../../README.md). There is no published release and no public download.

This guide connects nanobot to QQ through the official `qq` channel. The
official channel uses the botpy SDK and currently focuses on private messages.
For QQ group chat and OneBot v11 workflows, use the Napcat section in the full
chat-apps reference.

## What this guide builds

- a QQ bot application
- the `qq` channel enabled in nanobot
- one pairing-approved QQ private sender
- a running nanobot gateway

## Prerequisites

- A working local nanobot reply:

```bash
nanobot agent -m "Hello!"
```

- Access to the QQ Open Platform.
- A QQ account added to the bot sandbox for testing.

## Install

Install Percival from this checkout, as described in the [project README](../../../README.md). Linux is the supported platform. Do not install PyPI `nanobot-ai` as Percival.

Then run:

```bash
nanobot onboard --wizard
```

## Enable the QQ channel

Install the optional channel dependency:

```bash
nanobot plugins enable qq
```

In the QQ Open Platform, create a bot application and copy the AppID and
AppSecret. Add your QQ account to the sandbox test members, then merge this
snippet into `~/.percival/config.json`:

```json
{
  "channels": {
    "qq": {
      "enabled": true,
      "appId": "YOUR_APP_ID",
      "secret": "YOUR_APP_SECRET",
      "msgFormat": "plain"
    }
  }
}
```

Omitting `allowFrom` enables pairing-only mode. A new private sender should get
a pairing code before normal agent access.

## Run nanobot gateway

```bash
nanobot channels status
nanobot gateway
```

## Test a message

Send the QQ bot a private message from a sandbox account. It should return a
pairing code. Approve it from a trusted local surface:

```bash
nanobot agent -m "/pairing approve ABCD-EFGH"
```

Send the message again after approval.

## Security notes

- Prefer pairing-only mode for first setup. Add `allowFrom` only when you want a
  static allowlist.
- Keep sandbox testing separate from production publishing.
- Store QQ AppSecret through environment variables for deployed services.
- Use Napcat only when you intentionally need a QQ account bridge and group chat
  features.

## Troubleshooting

- If private messages do not arrive, confirm the sender is in the QQ bot sandbox
  and the gateway is running.
- If output formatting is unreliable, keep `msgFormat` as `"plain"`.
- If a first private message returns a pairing code, approve it before testing
  normal replies.
- If you need QQ groups, see the Napcat section in the full chat-apps reference.

## Next: memory, automations, MCP tools

- [Chat Apps reference](../chat-apps.md)
- [Pairing](../../configure/configuration.md#pairing)
- [AI Agent Memory](../memory.md)
- [Configure MCP tools](../../configure/mcp-tools.md)
