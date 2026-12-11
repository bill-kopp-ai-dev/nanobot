# Working on Percival

## Company ownership and decision authority

Percival and the related PBLabs applications and IaC belong to Positronic Bean
Labs (PBLabs), owned and operated solely by Bill Kopp
(`bill.kopp.dev@gmail.com`). Bill is the only person working on these projects
and the sole decision-maker and signatory for product, IaC, security, release,
and company decisions. Positronic is the technical agent/executor. Do not invent
additional reviewers, approvers, handoffs, or stakeholder acceptances. The company
site, `labs.positronicbean.com`, is under development and is not an operational
service or endpoint. This ownership statement does not itself change GitHub/Docker
Hub namespaces or authorize publication, deployment, or production changes.

Use proportional governance: record a decision once at the scope it covers and
reference it from affected plans; do not request duplicate approvals or repeat
the same validation across repositories when one traceable result suffices.
Keep only evidence that answers a material technical, security, release, or
operational question. Reuse current, applicable evidence instead of rerunning it.
Separate gates only when artifact, candidate, target, risk, or state actually
changes. A decision or approval does not claim an unperformed test or operation.

Percival is an independent project derived from HKUDS/nanobot. Development
takes place in `p-bean-labs/percival`, the repository formerly
`bill-kopp-ai-dev/nanobot`, which is public since the account migration; the
B13 review of the now-public history and the public description remain
operator pendencies. The I2 aligned local `nanobot-ai` metadata to 0.1.0
(committed at `0e7ff072`).
On 2026-12-06 the local distribution became `percival-ai` 0.2.0, and on
2026-12-11 the local metadata moved to `percival-ai` 0.2.1 for the corrected
candidate. That metadata does not publish a package. The same request replaces
the 2026-12-03 refusal of the default state name: the default directory is
`~/.percival`, and in the container `/home/nanobot/.percival`. Automatic copy of
a live `~/.nanobot` tree stays forbidden. Previous data remains there until an
explicit operator migration. The proposed open distribution uses Docker/OCI
as described below. Read the [project governance
decision](docs/percival-governance.md) before sync, contribution, CI or
publication work.

The prior I1 ADR and historical plan/report files were removed from this checkout
by the operator's 2026-10-29 documentation cleanup. The surviving
[contract handoff](docs/iac-p0-contract-handoff.md) is a historical snapshot, not
an executable schema or current plan. Use the active [Stage-2 tracker](docs/plans/closed/01-2026-10-27-stage-2-remediation-plan.md)
for current implementation decisions and verify account/namespace state before any
external action. The account migration already happened: the product and IaC
remotes use the owner account through the SSH alias `github.com-pblabs`, by
Bill's decision of 2026-12-11. Public disclosure is a separate action and is
not authorized by this file.

On 2026-10-23 the operator deferred I3; other local work keeps its own authorization.
Before the first public publication (I3.4), review the recommended owner migration with the operator:
the `org.opencontainers.image.source` label is baked into the published image digest,
and the plan forbids repointing an already published SemVer tag at different bytes.
Docker Hub push credentials belong to the protected release environment; anonymous
pull needs no local login.

The Python gateway owns agent execution, sessions, tools, memory, and security policy. WebUI and TUI share that runtime; keep execution and policy out of the clients.

## GitHub identities and credentials

Verified on 2026-12-11. The operator machine holds two SSH identities.

| SSH host | Key | GitHub account | Role |
|---|---|---|---|
| `github.com` | `~/.ssh/id_ed25519` | `bill-kopp-ai-dev` (id `266513903`) | Push without admin on `p-bean-labs/percival`, `p-bean-labs/positronic-bean-IaC` and `p-bean-labs/percival-osm`; read-only on `p-bean-labs/positronic-apps`. |
| `github.com-pblabs` | `~/.ssh/id_ed25519_pblabs` | `p-bean-labs` (id `281259585`) | Owner of all four repositories. |

`p-bean-labs` is a user account, not an organization. The product and IaC
remotes point at `git@github.com-pblabs:p-bean-labs/…` since Bill's decision
of 2026-12-11; `bill-kopp-ai-dev/pblabs-landing-pages` stays on `github.com`
because the owner key has no access to it. Git-level write was confirmed by
`git push --dry-run`; nothing was pushed.

`gh` authenticates only as `bill-kopp-ai-dev`, whose token lacks the
`workflow` scope, and the Actions permissions API of `p-bean-labs/percival`
returns 403 for that account. Secrets, protected environments, Actions
permissions, releases and attestations therefore need an API token for the
owner account, which only the operator can provide. Docker Hub authenticates
by token, not by SSH, and the machine has no registry credential.
`p-bean-labs/positronic-apps` advertises `object-format=sha256`, so its
content must be initialized with `git init --object-format=sha256`.
Credentials never appear in flags, logs, plans or commits.

## Task-specific guidance

| When working on | Read |
| --- | --- |
| Core boundaries, extensions, or internal types | [`.agent/design.md`](.agent/design.md) |
| Refactoring, fallbacks, or test selection | [`.agent/simplify.md`](.agent/simplify.md) |
| Path permissions, HTTP/MCP, or shell isolation | [`.agent/security.md`](.agent/security.md) |
| Dependency setup, WebUI transport, config, Windows, prompts, or persistence | [`.agent/gotchas.md`](.agent/gotchas.md) |
| Reusing verification evidence | [`.agent/workflow.md`](.agent/workflow.md) |
| WebUI/host compatibility | [`.agent/review-guide.md`](.agent/review-guide.md) |
| Upstream intake or contribution | [`docs/percival-governance.md`](docs/percival-governance.md), [`RUNBOOK-sync-upstream.md`](RUNBOOK-sync-upstream.md) |
| Percival release or publication | [`docs/percival-governance.md`](docs/percival-governance.md), [`docs/kg-release-notes.md`](docs/kg-release-notes.md), [`docs/releasing.md`](docs/releasing.md) |
| Docker/IaC architecture, runtime compatibility or distribution contracts | [Stage-2 tracker](docs/plans/closed/01-2026-10-27-stage-2-remediation-plan.md), [runtime contract](docs/agent-runtime-contract.md), [contract handoff](docs/iac-p0-contract-handoff.md) |
| KG, MCP/browser, authentication, CI or local product acceptance | [Stage-2 tracker](docs/plans/closed/01-2026-10-27-stage-2-remediation-plan.md) and the current owning product plan |
| Deploy/VPS, real-state cutover, production backup/restore, MCP promotion/canary | Explicitly deferred by Stage-2 §8.1; requires a new decision and separate plan |

## Docker-first IaC boundaries

- The current Percival campaign tracker is [Stage-2 remediation](docs/plans/closed/01-2026-10-27-stage-2-remediation-plan.md),
  with [owner actions](docs/plans/closed/02-2026-10-29-stage-2-owner-actions-guide.md) for external dependencies.
  The former product-readiness, qualification/distribution and closed-plan files were
  removed by the operator on 2026-10-29; do not restore them or treat their old paths
  as current trackers. Deployment/production rollout/VPS remain deferred by Stage-2 §8.1.
  I1's ADR/handoff decide P0 conflicts; separate approved direction, target interfaces
  and verified implementation. Examples are not real endpoints, namespaces, schemas
  or digests. Reports are evidence, not ADRs.
- This repository owns Percival code, production Dockerfiles/entrypoints, runtime
  contracts, tests and image CI. A separate IaC workspace owns OpenTofu, host bootstrap,
  deployment Compose, schemas and deploy/recovery tooling; the MCP index and individual
  MCPs have their own repositories. Share external contracts, not copies of product
  code or assumptions that Percival and Positronic have identical paths/CLIs.
- Target distribution: GitHub holds source/IaC/curation; protected GitHub Actions
  publishes approved releases once the I3/I5 pipelines are implemented and validated.
  Docker Hub is the target primary registry for official open images:
  `docker.io/pbeanlabs/percival` and `docker.io/pbeanlabs/percival-mcp-broker`.
  Weather and OSM are the first selected official MCPs; I3/I5 still must verify account
  permissions, publication and actual digests. Curated third parties use their
  verified upstream OCI registry, without mandatory mirroring. The GitHub MCP index
  is separate from Docker MCP Catalog; Catalog and GitHub Pages are optional.
- OpenTofu provisions infrastructure; idempotent cloud-init/bootstrap prepares the host;
  Compose owns the core, including the broker sidecar. The gateway's native MCP Manager
  owns its MCP containers through that broker. One lifecycle owner per container;
  Compose/WUD must not recreate native-managed MCPs. External management is explicit;
  WUD, if validated, is core-only. The core updater is external to the agent.
- Reuse the existing Python broker and manager. Only the broker receives Docker socket/CLI;
  gateway/LLM and ordinary MCPs do not. Preserve typed authorization, CAS, journal,
  backups and mount protections. No generic Docker execution tool or manifest-granted
  privileges. Socket separation does not prove total isolation: retain B23–B25's
  indirect-risk limits. Bill's decision for a target may be recorded once and reused
  while that target and risk remain unchanged.
- Existing direct MCP install/update operations accept local IDs or locally present
  RepoDigests and use `--pull=never`. The schema-2 catalog-install path is separate:
  it requires an explicitly pinned local index snapshot, a broker policy file
  provisioned independently of the catalog, local operator consent and an exact
  repo digest/platform. The broker verifies acquisition before manager install.
  Missing policy, unpinned/stale metadata, unsupported mounts or arbitrary pulls
  fail closed; catalog metadata never grants trust or runtime privilege.
  Preserve current clients/pins/policies until a compatible change is approved.
- MCP config schema 1 remains in its historical serialized shape. Schema 2 is enabled
  only by an explicit, backed-up CAS migration; downgrade is refused after catalog/app
  state changes or if server configuration no longer matches the v1 snapshot.
- Local builds/worktree candidates and `:dev` are development artifacts. Production
  consumes approved version tags plus real OCI digests, not builds from a VPS checkout.
  Image IDs are not manifest digests. Image CI must distinguish PR conformance without
  push from approved publication, recording source/version/platform/SBOM/scan and a
  clean anonymous pull/smoke. I1 chooses `pyproject.toml` as product version authority;
   I2 aligned inherited metadata/locks/defaults with Percival 0.1.0 locally.
   The launch version is now 0.2.1. A release
   candidate still needs its exact clean SHA and I3 evidence.
- I1 limits initial P0 support to one Percival instance per Docker daemon. New catalog
  installs require explicit local consent. Percival's broker default is broad host R/W
  with the existing protected-path exclusions; `mounts: []` means no bind and consumers
  must explicitly configure their intended profile. Existing configured servers retain
  their settings. Unsupported mandatory isolation is rejected, not claimed as enforced.
  Render/install-service stay separate compatibility paths; never run a second gateway
  writer on the Compose instance's state.
- Plan 09 (2026-12-06) changes only the default state directory to `~/.percival`
  (container `/home/nanobot/.percival`). That request replaces the 2026-12-03
  refusal of the default name. Automatic copy of a live `~/.nanobot` tree stays
  forbidden. Host layout `/srv/pblabs` stays with IaC. I4 is not done. Preserve
  supported internal paths until an explicit migration. Never rename or split
  state automatically, and never copy live config or fixture paths into templates.
  Validate effective UID/GID, secret files, init/signals and probes for each runtime
  mode; do not invent HTTP healthchecks for CLI or stdio. Server 27.x remains the
  current broker compatibility gate; the Engine 29 override is disposable-only.
- Desired state is `deployment.yaml`; external deployment tooling writes
  `deployment.lock` atomically after verified acquisition/start/readiness/persistence.
  The MCP Manager exports `capabilities.lock` from canonical `tools.mcpDocker` state;
  IaC/WUD must not write it or introduce a second registry. The IaC
  `deployment.lock` remains planned. The manager already exports
  a redacted `capabilities.lock` from configuration; observed runtime status
  and public catalog qualification remain pending. See the
  [manager contract](docs/mcp-manager-contract.md#capabilitieslock).
- Publishing a release never silently updates a host. Classify runtime-only versus
  migration-bearing changes; preserve compatible image/config/auth/data backups and
  rehearse restore. Image rollback does not undo data migration. Existing vulnerability
  policy applies to the exact candidate; documented triage is not a waiver.
  I1 separates pre-publication B13 approval from post-publication anonymous pull/smoke
  homologation; only homologated artifacts may enter a future deployment. VPS C2–C4/I9
  are deferred and are not current plan-completion criteria.
- P0 is open infrastructure only; premium GCP, entitlement, billing, marketplace,
  Kubernetes, private customer delivery and a proprietary registry need separate scope.
   Track current Percival implementation in A-001–A-012 and S2-NB-X01/X02 of the
   Stage-2 tracker; I1–I9 remain source-origin IDs. Removed legacy trackers do not
   erase technical work, but no separate owner handoff is needed: Bill owns Percival,
   IaC, and the related MCP applications. Track the actual dependency and evidence in
   the active plan rather than creating duplicate approval records.

## Development constraints

- Analyze the required behavior, state ownership, and root cause before extending existing code. Refactor when the structure causes the problem; a smaller diff does not justify another fallback.
- Do not add defensive tests for hypothetical internal states or unsupported combinations. Each new test needs a reachable path and a meaningful contract to protect.
- Do not run `ruff format`; mechanical formatting obscures git blame and creates unrelated diffs. This constraint takes precedence over the optional touched-file formatting in `CONTRIBUTING.md`.

## Project boundaries and gates

- Treat HKUDS/nanobot as a source of selected improvements, not an automatic
  authority for Percival's `main`. Review releases monthly and relevant urgent
  fixes out of cycle; document accepted, deferred and rejected changes with
  their source revisions. Prefer isolated patches or cherry-picks on a review
  branch. Follow the [B11 campaign exception](docs/percival-governance.md#b11-selective-upstream-intake)
  for the five plans Bill directed to run on private `main`. A broad merge
  needs a specific justification and full revalidation. Never rebase
  published `main` or fast-forward it to upstream. Follow the
  [runbook](RUNBOOK-sync-upstream.md).
- Send upstream PRs only for separable, generic fixes after the operator
  approves disclosure. Keep Percival-specific UI, memory, Docker-MCP work and
  branding in this project. Preserve third-party attribution and licenses.
- Percival's CI is the verification authority: `pytest`, `basedpyright
  nanobot` and `ruff check .`, plus affected UI, KG, packaging and Docker-MCP
  gates. The first Percival image release targets `linux/amd64` with Debian
  stable slim runtime bases. This is an image/architecture target, not a claim
  that every Linux host distribution, Windows or macOS has been qualified;
  Docker images initially target `linux/amd64`, with ARM64 only after its own
  build/smoke evidence. Inspect the current workflows rather than repeating historical platform claims. Reuse
  unaffected evidence per `.agent/workflow.md`; documentation-only changes need
  link/consistency checks and `git diff --check`, not an unrelated runtime rebuild.
  Upstream CI success or local tests do not close candidate-specific remote gates.
- Bill is the sole approver. For a multi-repository decision, one recorded approval
  covers all explicitly listed affected projects/artifacts; do not ask Bill to sign
  the same decision again in each tracker. Technical criteria still need evidence,
  and candidate/deploy/release approvals remain distinct when they concern a different
  artifact or operational action.
- An agent may draft release notes, but the operator approves the final
  changelog, known limitations and links to evidence for the exact candidate.
  No tag, public repository, package publication or release is authorized by
  a green local test or by a draft. B6/B7 real-bundle rehearsal/cutover are
  personally owned by the operator. Local acceptance, IaC integration, VPS deployment
  and public release are distinct gates; a requested source commit/push authorizes
  that operation only, not image publication, deployment or real-data cutover.

## MCP Docker operations

Use the [local operations runbook](docs/operations/mcp-docker-local-runbook.md) for Percival-managed MCPs. Identify ownership from manager state and labels; the Positronic TUI/CLI owns its own servers. Keep stdio (JSON-RPC stdout, no HTTP probe) separate from HTTP profiles, use manager CAS/revisions and immutable image IDs, preserve data and rollback, and redact secrets. The broker alone gets Docker access. Do not hand-edit state or run cleanup. Diagnostic health/doctor does not prove MCP readiness; verify `initialize`, `tools/list`, and a safe call through the owning manager.
