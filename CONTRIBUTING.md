# Contributing to Percival

Percival is the private project in this checkout. Positronic Bean Labs owns it, and Bill Kopp (`bill.kopp.dev@gmail.com`) is the sole decision-maker. Read [AGENTS.md](AGENTS.md), [project governance](docs/percival-governance.md), and the [upstream intake runbook](RUNBOOK-sync-upstream.md) before you sync, publish, or send anything outside this tree.

Work lands on Percival's own `main`. Do not fast-forward that branch to HKUDS/nanobot, and do not rebase a published `main`. A change goes upstream only when it is a separable, generic fix and the operator has approved the disclosure. Percival branding, UI, memory, and Docker-packaged MCP stay in this project.

GitHub issues are disabled on `bill-kopp-ai-dev/nanobot`. Record an issue as a Markdown file under `docs/issues/` when the work needs a file. Do not open an HKUDS/nanobot issue or pull request for Percival work.

WebUI and remote-host interface changes follow the [client/host compatibility review checklist](.agent/review-guide.md): independent client and server upgrades, host isolation, and update guidance a reader can act on.

The supported platform is Linux. Verification for this tree is `pytest`, `basedpyright nanobot`, and `ruff check .`, plus the UI, knowledge-graph, packaging, and Docker-MCP gates that the change affects. Do not run `ruff format`. The tree predates that formatter, and a format pass produces unrelated diffs.

## Development setup

From this checkout, on Linux, with Python 3.11 or newer:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
pytest
ruff check .
```

The stricter environment used by CI is:

```bash
uv sync --all-extras --dev
uv run --no-sync python -m scripts.install_channel_dependencies --all-channels
uv run --no-sync basedpyright nanobot
uv run --no-sync ruff check .
```

Keep `--no-sync` on the last commands. Channel dependencies come from their package manifests and are installed by the setup step. A source checkout also needs [Bun](https://bun.sh/) to run `tui/` and to rebuild stale `webui/` assets.

## Releases

Percival has no published release. The launch version is 0.2.0. Local metadata is `percival-ai` 0.2.0. That name does not publish a package, create a tag, or open a public repository. The default state directory is `~/.percival`. On 2026-12-06 that default replaced the 2026-12-03 refusal of the name. Automatic copy of a live `~/.nanobot` tree stays forbidden. The first image target is `linux/amd64` on Debian stable slim.

Follow [docs/releasing.md](docs/releasing.md) and [project governance](docs/percival-governance.md). The operator approves the exact candidate before any tag, public repository, or package upload. The publication order under [Inherited HKUDS/nanobot notes](#inherited-hkudsnanobot-notes) is that project's release process.

## Upstream maintainers

These people maintain HKUDS/nanobot. They are not the approvers for Percival.

| Maintainer | Role on HKUDS/nanobot |
|---|---|
| [@re-bin](https://github.com/re-bin) | Project lead; reviews community PRs and handles merges |
| [@chengyongru](https://github.com/chengyongru) | Reviews community PRs and may approve them; merges are handled by the project lead |

## Inherited HKUDS/nanobot notes

The sections below are kept so a selective upstream patch can be compared with the upstream project's own rules. They describe HKUDS/nanobot. They do not authorize a Percival branch, a Percival tag, or a Percival package.

### Starting work on HKUDS/nanobot

On a checkout of HKUDS/nanobot, sync that repository and create a topic branch:

```bash
git fetch upstream
git switch main
git pull --ff-only upstream main
git switch -c your-topic-branch
```

Use the remote name that checkout already uses. Keep unrelated local changes out of the topic branch.

### HKUDS contribution shape

Upstream PRs are used there for a focused feature, a bug fix, a documentation change, a small tweak, a scoped refactor, or an API or configuration change whose impact is written down. Larger upstream work starts as an issue or a draft PR in that repository.

### HKUDS release packaging

A stable HKUDS/nanobot install must never combine Python from one version with a terminal UI from another. That project's publication order is:

1. Before pushing a tag, set the package version, verify the exact candidate, build the source distribution, all five platform wheels and terminal-UI archives, and review the applicable licenses, notices, and source materials.
2. Merge the release preparation, verify that its packaged sources match the checked candidate, then publish the matching GitHub release tag (`vX.Y.Z`). Recheck any changed sources first.
3. Attach the preverified terminal-UI archives and checksums to the matching GitHub Release. Alternatively, manually run **Publish Terminal UI** for the exact tag with the compliance review confirmed; reverify its outputs, since a rebuild does not preserve the preflight artifact hashes.
4. Verify every platform archive and checksum is publicly downloadable for fallback and source-built installations, then publish the same `X.Y.Z` source distribution and five platform wheels to PyPI.

Each of those platform wheels contains the built WebUI and the matching native terminal UI. Pip chooses the wheel for the machine. The universal wheel produced by `uv build` is only an intermediate in that process: `scripts/build_tui_wheels.py` is the upstream checklist tool, and that intermediate is not the upload. The source distribution stays platform-neutral and does not bundle native binaries.

Both the wheel's `nanobot/tui/bin/` bundle and its matching archive must contain the executable, target-specific third-party notices, project and runtime licenses, corresponding application source, and a checksum manifest. Never upload a naked terminal-UI executable. Preserve published archives and their source materials. Review the minimum OS, libc, architecture, and runtime CPU requirements when changing Bun or OpenTUI. Never apply portable platform tags without checking their binaries. A source checkout uses an editable Python install, runs `tui/` with Bun, and rebuilds stale `webui/` assets locally.

Percival does not follow that five-platform publication sequence. Linux is the supported platform, and publication waits for the gates in [docs/releasing.md](docs/releasing.md).

## Contribution license

A contribution to this tree is licensed under the MIT License in [LICENSE](LICENSE). Submit only work you have the right to submit. Keep the copyright and attribution already recorded for HKUDS/nanobot and other third parties. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Code style

Keep Percival small, clear, and readable.

When contributing, please aim for code that feels:

- Simple: prefer the smallest change that solves the real problem
- Clear: optimize for the next reader, not for cleverness
- Decoupled: keep boundaries clean and avoid unnecessary new abstractions
- Honest: do not hide complexity, but do not create extra complexity either
- Durable: choose solutions that are easy to maintain, test, and extend

In practice:

- Line length: 100 characters (`ruff`)
- Target: Python 3.11+
- Linting: `ruff` with rules E, F, I, N, W (E501 ignored)
- Async: uses `asyncio` throughout; pytest with `asyncio_mode = "auto"`
- Prefer readable code over magical code
- Prefer focused patches over broad rewrites
- Do not run `ruff format`, and do not mix mechanical formatting, line wrapping,
  import sorting, or quote churn into a change.
- If a new abstraction is introduced, it should clearly reduce complexity rather than move it around

## CI workflows

Percival's supported platform is Linux. The Python test workflow runs on `ubuntu-22.04`. Other workflows in this tree use `ubuntu-latest`. Do not add Windows or macOS jobs, larger runners, self-hosted runners, paid Marketplace actions, or large long-lived artifacts. A runner change needs its own decision in [project governance](docs/percival-governance.md).

## Questions

Questions about Percival go to Bill Kopp at `bill.kopp.dev@gmail.com`. Product and services questions go to `positronicbeanlabs@gmail.com`. See [COMMUNICATION.md](COMMUNICATION.md).

Questions about HKUDS/nanobot belong to that project and its maintainers.
