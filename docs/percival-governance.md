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
from HKUDS/nanobot. Development continued in the then-current private
repository, and the operator planned a separate public Percival repository
after the planned changes and validation. Repository creation and the transfer
of private history needed their own operator approval and were granted on
2026-12-11, superseding the expectation recorded here. A public release, a
tag, an image publication, a registry push and a deployment remain subject to
separate operator approval. I2 aligns local `nanobot-ai`
metadata to 0.1.0; **no published Percival release** follows from that change.
On 2026-12-06 the operator set the launch version to 0.2.0 and the local
distribution name to `percival-ai`; on 2026-12-11 the local metadata moved to
0.2.1 for the corrected candidate. Local metadata `percival-ai` 0.2.1 does not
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
That campaign ran while `main` was still private; since the 2026-12-11 change
the repository and its history are public, so later intake integrates into the
public `main` under the B13 review of that already-public history.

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
do not assume that all private commits will be published. The public repository
already exists (`p-bean-labs/percival`) and carries the pre-migration history
as a consequence of the 2026-12-11 visibility change; reviewing that now-public
history and replacing the inherited upstream repository description are operator
pendencies that this change does not resolve.

## I1: open distribution contracts and release sequencing

**Operator confirmations:** 2026-10-23. At that date the GitHub owner was
`bill-kopp-ai-dev` and `p-bean-labs` was the planned future Positronic Bean
Labs owner. Docker Hub uses `pbeanlabs`, independently of that GitHub
migration. Local access was not configured then, and remote permissions and
image/repository availability had not been checked. Both the owner and the
access state are superseded by the 2026-12-11 confirmation below.

Subsequent evidence: the then-private repository's SSH commit/push to `main`
succeeded for `eb4e3555` (I1 documentation). This does not verify Actions
credentials, Docker Hub push authorization, public repository creation or
registry availability.

At that decision the private development repository was `bill-kopp-ai-dev/nanobot`,
and a separate reviewed public repository named `percival` was to be created,
first under the current owner and then under `p-bean-labs`. A migration of
ownership was never approval to disclose private history or publish an image,
and the decision itself created no remote repository. The naming and the remote
state changed on 2026-12-11: there is now a single repository,
`p-bean-labs/percival`, and its history is public.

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

**Repository and identity state, verified 2026-12-11.** `p-bean-labs` is a
GitHub *user* account (id `281259585`), not an organization, and it owns the
four `p-bean-labs/*` repositories. The `bill-kopp-ai-dev` account (id
`266513903`) keeps push without admin on `p-bean-labs/percival`,
`p-bean-labs/positronic-bean-IaC` and `p-bean-labs/percival-osm`, read-only
access on `p-bean-labs/positronic-apps`, and admin on the private
`bill-kopp-ai-dev/pblabs-landing-pages`.

| Repository | Visibility | Object format | Role |
|---|---|---|---|
| `p-bean-labs/percival` | public | SHA-1 | Product source; `bill-kopp-ai-dev/nanobot` now redirects here. |
| `p-bean-labs/positronic-bean-IaC` | private | SHA-1 | Infrastructure workspace. |
| `p-bean-labs/positronic-apps` | public | SHA-256 | Bundle and attestor content; must be initialized with `git init --object-format=sha256`. |
| `p-bean-labs/percival-osm` | public | SHA-1 | OSM MCP application. |
| `bill-kopp-ai-dev/pblabs-landing-pages` | private | SHA-1 | Company site; the owner key has no access, so it stays on the personal account. |

By Bill's decision of the same date, the product and IaC remotes use the owner
account through the SSH alias `github.com-pblabs`
(`git@github.com-pblabs:p-bean-labs/…`), while the site remote stays on
`github.com`. Git-level write was confirmed with `git push --dry-run`; nothing
has been pushed. The machine-level identity and credential table lives in
[`AGENTS.md`](../AGENTS.md) under "GitHub identities and credentials" and is not
restated here.

Credential state on the same date: `gh` authenticates only as
`bill-kopp-ai-dev`, its token lacks the `workflow` scope, and the Actions
permissions API of `p-bean-labs/percival` returns 403 for that account. No
API token exists for the owner account, and the machine holds no Docker Hub
credential. Secrets, protected environments, Actions permissions, releases,
attestations and registry pushes therefore remain operator actions and are not
authorized by this document. Credentials never appear in flags, logs, plans or
commits.
