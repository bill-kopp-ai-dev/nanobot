---
name: update-setup
description: "One-time setup wizard for the nanobot upgrade skill. Triggers: setup update, configure update, 设置更新, 初始化更新."
---

# Update Setup

Generate a personalized upgrade skill in Nanobot's agent workspace.

Use the absolute `<agent-workspace>/skills/update/SKILL.md` path, where
`<agent-workspace>` is shown in the system prompt. Never substitute a project-relative
path. If the write is rejected, ask the user to select the agent workspace or enable
Full Access before rerunning setup.

This checkout is Percival. Update it the way the project README does: pull this
checkout and reinstall that same tree. Do not update it with `pip install nanobot-ai`,
`uv tool install nanobot-ai`, or `pipx`. Those commands install HKUDS from PyPI.
They are not a Percival release.

## Step 1: Check Existing

Use `read_file` to check if `<agent-workspace>/skills/update/SKILL.md` already exists.

If it exists, ask the user: "An upgrade skill already exists. Reconfigure?" Wait for the user's reply. If no, stop here.

## Step 2: Current Version

Use `exec` to run `nanobot --version`. Tell the user the current version.

## Step 3: Confirm Required Inputs

CRITICAL: Do not write `<agent-workspace>/skills/update/SKILL.md` until the checkout
path is explicitly confirmed by the user. If you cannot get a clear answer, stop
and ask the user to rerun this setup when they know where this checkout lives.

Ask the user the questions below, one at a time, in your response text. Wait for
the user's reply before proceeding to the next question. If you cannot get a clear
answer, stop without writing the skill.

**Question 1 — Checkout path:**

```
question: "Where is this Percival checkout? Enter an absolute path or a path relative to this workspace:"
```

The path must be this checkout, the tree the project README installs. Do not
substitute a PyPI package name.

**Question 2 — Optional dependencies:**

```
question: "Which optional dependencies do you need? List names separated by spaces, or reply 'none'. Available: api, azure, bedrock, langfuse, olostep. Channel dependencies are installed from their manifests when the gateway starts."
```

Parse the reply. If the user says "none" or similar, set extras to empty. Otherwise collect the valid names.

**Question 3 — Proxy:**

```
question: "Do you need an HTTP proxy to reach the git remote?"
options: ["no", "yes"]
```

If yes, ask one more time for the proxy URL: `question: "Enter proxy URL (e.g. http://127.0.0.1:7890):"`.

## Step 4: Generate Skill

Build the extras string. If the user selected dependencies, format as `[dep1,dep2,...]`. Otherwise omit the brackets entirely.

The upgrade command is the README reinstall of this checkout:

```
cd <SOURCE_CHECKOUT> && git pull --ff-only && python -m pip install -e ".[EXTRAS]"
```

Quote the source checkout path if it contains spaces. When extras are empty, the
install command is `python -m pip install -e .` with no brackets.

The preflight check is:

```
test -d <SOURCE_CHECKOUT> && test -d <SOURCE_CHECKOUT>/.git && test -f <SOURCE_CHECKOUT>/pyproject.toml
```

Quote the source checkout path in the preflight check if it contains spaces.

Build the skill content. If proxy is configured, add `export http_proxy=URL` and `export https_proxy=URL` lines before the upgrade command.

Use `write_file` to write `<agent-workspace>/skills/update/SKILL.md` with this content:

```
---
name: update
description: "Upgrade nanobot to the latest version. Triggers: upgrade nanobot, update nanobot, 升级nanobot, 更新nanobot."
---

# Update Nanobot

1. (If proxy configured) Set proxy: `export http_proxy=URL && export https_proxy=URL`
2. Use `exec` to run the preflight check: <PREFLIGHT_CHECK>. If it fails, stop and tell the user to rerun `update-setup` because the saved checkout path no longer matches this environment.
3. Use `exec` to run the upgrade command: <UPGRADE_COMMAND>
4. Use `exec` to verify: `nanobot --version`
5. Tell the user the new version. Say: "Run `/restart` to restart nanobot and apply the update. If `/restart` is unavailable in this channel, restart the nanobot process manually."
```

## Step 5: Confirm

Only after `write_file` succeeds, tell the user:
"Upgrade skill created. Say 'upgrade nanobot' when you want to update."
