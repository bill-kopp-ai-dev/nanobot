# Percival: upstream, CI and release governance

## Company ownership and decision authority

Percival and the related PBLabs projects belong to Positronic Bean Labs
(PBLabs), owned by Bill Kopp (`bill.kopp.dev@gmail.com`). Bill is the sole
final decision-maker for decisions requiring owner or company approval.
Technical review, implementation, and routine operations may be delegated, but
delegation does not transfer final approval authority. The company site,
`labs.positronicbean.com`, is under development and is not an operational
service or endpoint. This ownership statement does not itself change repository
or registry namespaces, grant runtime access, or authorize publication,
deployment, or production changes.

**Operator decision:** 2026-10-06. Percival is an independent project derived
from HKUDS/nanobot. Development continues in the current private repository;
after the planned changes and validation, the operator will create a separate
public Percival repository. A public release, repository creation and transfer
of private history require separate operator approval. I2 aligns local `nanobot-ai`
metadata to 0.1.0; **no published Percival release** follows from that change.
On 2026-12-06 the operator set the launch version to 0.2.0 and the local
distribution name to `percival-ai`. Local metadata `percival-ai` 0.2.0 does not
publish a release, create a tag, or upload a package.
The inherited `nanobot-ai` 0.3.5 remains historical artifact metadata.
`pip install percival-ai` is not an installer for this checkout.
Open Docker/OCI distribution and the account/naming contracts are recorded in the
[Stage-2 tracker](plans/closed/01-2026-10-27-stage-2-remediation-plan.md). The
2026-10-23 I1 ADR file is no longer in this checkout.

## B10: contributions to HKUDS/nanobot

Upstream PRs are selective, not the default way to develop Percival. Propose
only general-purpose, separable fixes that the operator approves for public
disclosure and wants to maintain in common. Keep Percival branding, UI,
memory, Docker-packaged MCP integration and project-specific behavior in
Percival. Do not send proprietary or private-project material upstream.
Always preserve applicable licenses and attribution when reusing code.

## B11: selective upstream intake

Review upstream releases/changes monthly and out of cycle for relevant
security fixes or serious bugs. This is a review cadence, not an automatic
merge or an obligation to take every release or follow a particular version.
Record the reviewed upstream revision and decision, including deferred
changes. For each selected change, work in an integration branch, identify
its original commit/release and license, adapt deliberately, run affected
gates and review the resulting diff before integrating into Percival. Prefer
isolated patches or cherry-picks; use a broad merge only when its benefits
outweigh the conflicts and full revalidation. Do not rebase published `main`.
See [sync runbook](../RUNBOOK-sync-upstream.md) for the procedure.

**Pre-release campaign exception.** Bill Kopp directed that the five
Percival upstream intake plans be implemented directly on the private `main`.
Percival has yet to launch and Bill is the sole contributor. This replaces
the integration-branch step for this campaign. The remaining B11–B13 checks
and authorities continue to apply. [Campaign, plan 01](plans/01-2026-11-30-upstream-tls-network.md).

## B12: Percival-owned verification

Percival's own CI and release gates, on the exact candidate commit, are the
source of truth; a green HKUDS run is not evidence that Percival passes. Keep
useful upstream checks where they cover supported Percival behavior, adding
Python, UI, KG, packaging and, when implemented, Docker-MCP checks. Run
affected checks after each upstream import and the full release gate before
tagging. Document any changed gate and its reason. Supported platform is
Linux only. The 2026-10-25 static review of `.github/workflows/ci.yml`,
`kg-platform.yml` and `tui-release.yml` found no Windows/macOS jobs; the earlier
statement that CI still contained them is superseded. This is source inspection,
not a successful workflow run. Candidate-specific remote conformance remains C1;
packaging/publication and supported image platforms keep their own release gates.

## Manual de operação e manutenção

O [manual operacional dos MCPs Docker locais](operations/mcp-docker-local-runbook.md)
concentra inventário seguro, build, atualização, rollback, backup/restore de
Notes/Khan, contenção de incidentes (falso `unhealthy` em stdio, SIGTERM/PID 1),
revisão trimestral, gatilho urgente por CVE e política de retenção de imagens
intermediárias. Em 2026-12-03 o rascunho que copiava o estado de runtime para
`~/.percival` foi removido, e essa cópia automática ficou sem aprovação. O pedido
de 2026-12-06 substitui essa recusa só no nome padrão: o diretório padrão passa
a `~/.percival` (no container, `/home/nanobot/.percival`). A cópia automática
continua fora. Os dados já gravados em `~/.nanobot` permanecem lá até uma
migração explícita do operador. O layout de host `/srv/pblabs` continua com IaC.
O aceite F7 não fecha sem que o manual esteja revisado e vinculado
a partir deste parágrafo.

## B13: release authority

The agent can draft `docs/kg-release-notes.md` and the canonical changelog,
known limitations, migration/rollback guidance and cross-references. The
operator reviews the final version and explicitly signs off the exact release
candidate before any tag push, public repository publication, GitHub Release
or package upload. Cite test/CI evidence from that commit and distinguish
synthetic from real-bundle/provider validation. B6/B7 real-bundle rehearsal
and production cutover remain operator-owned; neither is implied by a
documentation update. Unfinished planned features are not advertised as
shipped. The public repository should use reviewed history, with secrets,
private data, dependency licenses and provenance checked before publication;
do not assume that all private commits will be published.

## I1: open distribution contracts and release sequencing

**Operator confirmations:** 2026-10-23. The current GitHub owner is
`bill-kopp-ai-dev`; the future Positronic Bean Labs owner is `p-bean-labs`.
Docker Hub uses `pbeanlabs`, independently of that future GitHub migration.
Local access is not configured yet, per the operator; permissions and image/repository
availability have not been checked remotely.

Subsequent evidence: the private repository's SSH commit/push to `main` succeeded
for `eb4e3555` (I1 documentation). This does not verify Actions credentials,
Docker Hub push authorization, public repository creation or registry availability.

The private development repository stays `bill-kopp-ai-dev/nanobot`. The separate
reviewed public source repository will be named `percival`, under the current owner
if published before migration, then under `p-bean-labs`. A migration of ownership is
not approval to disclose private history or publish an image. The decision creates
no remote repository and changes no remote URL.

The historical [handoff](iac-p0-contract-handoff.md) records the P0 contracts,
restricted broker acquisition, catalog consent, the one-instance-per-daemon limit
and the bill-owned contract reviews. Those records add to the historical
local-only/B20 decisions without activating repository
sources, changing current server permissions or implementing the new schemas/API.

For the first public release, B13 reviews the exact final source/version, completed
scope, applicable local/Actions evidence, image scans and recovery plan **before**
publication. Public anonymous pulls and registry smoke tests necessarily follow
publication and gate **homologation/promotion**, not permission to publish. A published
image failing those checks is not homologated and cannot enter the deployment bundle.
No Critical/High waiver or bypass of candidate-specific product gates is implied.

Public C3/C4 and I9 are not prerequisites for the first publication; they remain
distinct target-specific deployment/acceptance gates after homologation. Any required
earlier private staging/transfer needs its own authorization. Source publication,
image publication, registry homologation and real-data cutover keep separate evidence
and approvals. No operational release/deploy authorization was granted by I1.

**Operator confirmation, 2026-12-11.** The Percival source repository is
`p-bean-labs/percival` (numeric id `1188236610`, node id `R_kgDORtMNQg`), and
it is public. It is the same repository previously named
`bill-kopp-ai-dev/nanobot`, so the statements above that the public repository
has not been created and that development stays in a private repository are
superseded. The OCI source and documentation labels point to this repository.
This confirmation records identity and visibility only: it does not approve a
tag, a package, an image publication, a registry push or a deployment, and the
B13 review of the exact candidate still applies. The repository's history is
public as a consequence of that visibility; the B13 requirement to review that
history before further publication is unchanged.
