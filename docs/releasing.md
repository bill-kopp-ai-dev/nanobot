# Release checklist

**Percival candidate:** read [governance](percival-governance.md) and
[candidate KG release notes](kg-release-notes.md) first. This checklist
retains inherited nanobot instructions for reference; references below to
five platform wheels, macOS/Windows archives, HKUDS documentation and
`nanobot-ai` publication do **not** constitute a Percival release recipe.
The first Percival image target is `linux/amd64` with Debian stable slim runtime
bases. This does not claim qualification of every Linux host distribution,
Windows, or macOS. Standalone native TUI artifacts and Python package channels
are separate scope decisions; their inherited packaging/CI still require
reconciliation before those release gates can be closed.
Use applicable checks with the inherited [Release Packaging Contract](../CONTRIBUTING.md#release-packaging-contract).
Preparing a release does not publish it. Pushing a Git tag, publishing a GitHub Release,
uploading to PyPI, and deploying the documentation are separate operations.

## Prepare a candidate

1. Choose the previous release and the exact candidate commit. Work in a clean worktree;
   do not include local configuration, session data, credentials, or unrelated changes.
2. Update `project.version` in `pyproject.toml` and the final source-only fallback in
   `nanobot/__init__.py`. Private WebUI/TUI package versions are not the Python release version.
3. Review the changes since the previous tag. Write highlights, upgrade and rollback guidance,
   contributor acknowledgements, and the full changelog. Verify counts against the final
   range; commit counts are not merged-PR counts. Coordinate security disclosures separately.
4. Run the Python, WebUI, and TUI checks from CI. Confirm the final commit's CI status, not
   just an earlier PR head. Review installation, configuration, session, and API changes.
5. Build in a clean output directory with `uv build --out-dir <artifact-directory>`.
   Do not set `NANOBOT_SKIP_WEBUI_BUILD`. The build hook bundles the WebUI in the sdist and
   wheel; the wheel is built from the sdist.
6. Check the intermediate distributions with `twine check`, inspect their contents, and record SHA-256
   hashes. Test installation in an isolated environment outside the source checkout, then
   test upgrading from the previous stable version using disposable configuration and sessions.
   Do not use a maintainer's live workspace for migration tests.
7. Prepare Percival's own release documentation and source links pinned to
   the checked candidate. The inherited `Re-bin/nanobot-web` process applies
   to HKUDS/nanobot, not automatically to Percival. Never advertise an
   unpublished version as publicly available.
8. Review the pinned Bun/OpenTUI licenses and notices before pushing the tag. Verify the runtime
   versions match the lockfile and notices.
9. Define and verify the first **`linux/amd64` Percival image release**, targeted
   to Debian stable slim runtime bases, before release. This image target does not
   claim host qualification for every Linux distribution, Windows or macOS. The
   inherited five-platform TUI packaging workflow below
   must be adapted and tested; it is **not** a completed Percival gate.
   For selected Linux targets, verify archive checksums, manifests, binary
   architecture, notices/licenses, embedded source, wheel RECORDs/tags,
    and first launch from the installed package with no network download. Also
    verify that source distributions fail with actionable guidance unless an
    external matching client is explicitly configured by `NANOBOT_TUI_BIN`.
    Record exact-head CI and artifact hashes.
10. **KG platform gate** (Percival only, Linux-only — operator decision
    2026-10-06): before tagging any KG-capable release, confirm that
    `.github/workflows/kg-platform.yml` is green on `ubuntu-latest`. The
    Linux matrix asserts (a) the bundle lock uses `fcntl` and interoperates
    with `flock`, (b) a cross-process writer blocks a concurrent reader
    for the expected budget, and (c) the chat provider audio capability
    remains opt-in (`LLMProvider.supports_modality("audio", …)` is `False`
    by default); AK audio instead uses the configured Groq Whisper STT
    service. A red or skipped workflow is a release blocker for the KG
    feature set, but does not block TUI/WebUI-only releases when KG has
    not changed. Record the workflow run URL alongside the release notes
    for the KG candidate. Verify the full Percival Linux CI and packaging
    gates as well. A 2026-10-25 reading of `ci.yml`, `kg-platform.yml` and
    `tui-release.yml` found no Windows or macOS jobs (B12); that reading is
    source inspection, not a green run on the candidate. The inherited TUI
    notes below still name five targets and are not the Percival gate.
11. Have the operator sign off the final changelog, known limitations and
    evidence on the exact candidate SHA before tagging or publication.
    B6/B7 real-bundle rehearsal/cutover are operator-owned; do not claim
    they passed based on synthetic tests. Merge the release-preparation PR
    only after its current checks and reviews pass. Confirm the merged source
    tree matches the tested candidate; if it does not, rebuild and recheck
    before tagging. Reconcile the final changelog and documentation source
    references. The tag must point to this verified commit, not an unchecked
    later `main` tip.

### Inherited nanobot TUI preflight (not yet Percival release instructions)

The steps below are retained to identify which build and license checks
must be adapted for selected Linux targets; do not treat the five-platform
outputs as Percival artifacts.

Use Bun 1.4.4 and a clean checkout. The local build and packaging scripts do not require a
tag or GitHub Release. Run targets sequentially because native dependency preparation modifies
the shared `node_modules` directory:

```bash
cd tui
bun install --frozen-lockfile
bun scripts/prepare-target.ts <target>
bun run build -- <target>
# For darwin-* only: ad-hoc sign dist/nanobot-tui-<target> before the next steps.
bun scripts/release-notices.ts <target>
python3 scripts/package-release.py <target>
```

Repeat for `darwin-arm64`, `darwin-x64`, `linux-arm64`, `linux-x64`, and `win32-x64`.
On macOS, use `codesign --force --sign - <binary>` and verify the signature. The publication
workflow uses pinned `rcodesign` on Linux. Keep the ten `.zip`/`.zip.sha256` outputs in a
candidate-specific directory, alongside the Python build intermediates and provenance manifest.
Do not include local configuration, instance backups, or test environments in upload selections.

### Inherited nanobot five-platform PyPI wheel build (not yet Percival)

From the exact release checkout, after `uv build` and the native archive checks:

```bash
uv run python -m scripts.build_tui_wheels \
  --wheel <intermediates>/percival_ai-X.Y.Z-py3-none-any.whl \
  --tui-dir <verified-tui-archives> \
  --out-dir <final-wheels>
```

The script verifies the Python version and RECORD, native checksums, architecture, notices and
embedded source against the checkout, then writes five wheels with complete TUI bundles and
regenerated RECORDs. It refuses to overwrite an existing candidate. `--target <target>` builds
one platform for a targeted check. Minimum tags are macOS 13, manylinux glibc 2.17 and Windows
x64; x64 builds use Bun's baseline (SSE4.2) runtime instead of requiring AVX2. Recheck both Bun
and OpenTUI when upgrading either dependency. No musl or Windows ARM64
wheel is provided. Native execution checks must still validate the actual binaries; tags alone
do not prove compatibility. Test pip selection for all five supported platforms.

The final PyPI upload set is **five platform wheels plus one source distribution**. Do not upload
the intermediate `py3-none-any.whl` or native ZIPs to PyPI. Keep the source distribution produced
by the same build; it remains usable for Python/classic and WebUI installations on other platforms.

Keep an artifact manifest with the source commit, version, filenames, hashes, checks performed,
and any remaining release gates. Rebuild and recheck if the packaged source changes.

## Publish, with maintainer approval

For Percival, publication is a **separate operator-authorized action** after
the first `linux/amd64` image artifact set (target runtime base: Debian stable slim),
destination and version have been approved and verified. This is not a host-support
claim for every Linux distribution, Windows or macOS. The commands and counts in the inherited sequence below describe
nanobot-ai; do not run them to publish Percival as-is. Check the reviewed
public repository history, credentials/data, licenses and provenance first.

1. Confirm all pre-tag gates above are complete. Create and push exactly
   `vX.Y.Z`; do not move or reuse a published version tag.
2. Create the matching GitHub Release. A draft may be used while assembling its attachments.
   Pushing the tag alone does not run `Publish Terminal UI` or upload anything to PyPI.
3. Attach the already verified five TUI archives and their `.sha256` files, after confirming
   the tag's packaged sources match the artifact manifest. Verify the uploaded bytes match
   their preflight hashes; never upload a naked executable.
4. If instead rebuilding through **Publish Terminal UI**, use `tag=vX.Y.Z` and confirm the
   already completed compliance review. Wait for all five targets and repeat artifact checks
   on those new outputs. Do not substitute their new bytes under the old artifact hashes.
5. Make the GitHub Release and all TUI attachments publicly available. Verify their public
   downloads for fallback/source-built installations. Supported platform-wheel installs do not
   need these downloads to start the TUI.
6. Upload only the checked `percival_ai-X.Y.Z.tar.gz` and the five final platform wheels
   to PyPI. Do not upload the intermediate universal wheel or stale files from a shared `dist/` directory. This repository has no
   automatic PyPI publication workflow.
7. Verify installation from PyPI, bundled WebUI startup, and bundled TUI startup without downloads in
   clean environments. Merge the prepared wiki PR only when the stable package is available:
   merging its `main` deploys the site automatically. Confirm all localized `/docs/latest/`
   routes select the new version and old version links still work.
8. A Percival announcement waits for the operator's sign-off on the exact candidate.
   This checkout does not keep an upstream release archive. Complete any coordinated advisory publication and
   reporter notification with the operator.

## Docker image and installation bundle registry

The Docker distribution has three distinct public identities. Keep them
separate; each one needs its own approval before use.

| Role | Identity | State on 2026-12-11 |
|---|---|---|
| Source repository | `p-bean-labs/percival` (id `1188236610`, node `R_kgDORtMNQg`) | Public, branch `main`. The OCI `source` and `documentation` labels point here. |
| Image registry | Docker Hub namespace `pbeanlabs`, gateway repository `docker.io/pbeanlabs/percival` and broker repository `docker.io/pbeanlabs/percival-mcp-broker` | User account of Bill Kopp, 0 public repositories on 2026-12-11. Push permission unverified. |
| Bundle and publication repository | `p-bean-labs/positronic-apps` (id `1492901350`, node `R_kgDOWPvd5g`) | Public, empty at the first phase. Holds the agent and MCP server images, the installer bundle, the attesting workflow at `.github/workflows/attest-bundle.yml` and, by Bill's decision of 2026-12-11, the protected image promotion routine. |
| IaC repository | `p-bean-labs/positronic-bean-IaC` (id `1470118955`, node `R_kgDOV6A8Kw`) | Private. The bundle records its revision. |

**Canonical image repository (decided 2026-12-11).** The gateway image is
published as `docker.io/pbeanlabs/percival` and the broker as
`docker.io/pbeanlabs/percival-mcp-broker`, by Bill's decision of 2026-12-11.
The distribution Compose, the installer bundle and the guide use this
reference, and the promotion maps the local build tag to it without rebuilding.
Local tags such as `percival-gateway:ci` and `percival-gateway:0.2.0-209f306`
are local names, not registry identities. Only the push permission
verification remains open, as an operator action in step P0-A.

The bundle is published as an immutable release of `p-bean-labs/positronic-apps`
and attested at `refs/tags/vX.Y.Z`. The installer receives three trust inputs
from an operator-controlled policy, never from the bundle: `--repo
p-bean-labs/positronic-apps`, `--signer-workflow
p-bean-labs/positronic-apps/.github/workflows/attest-bundle.yml` and
`--source-ref refs/tags/vX.Y.Z`. The attesting workflow does not exist yet; it
is implemented in the installation phase at that fixed path.

The release tag identifies the published bundle bytes. The bundle metadata
records the product and IaC revisions it was generated from, so the check that
the tag resolves to the reviewed IaC revision becomes a check that the recorded
IaC revision matches the reviewed one.

The download and the attestation verification are anonymous. The Docker Hub
push credentials and the attestation key live in the protected release
environment of the publishing workflow; no credential reaches the user
installer.

## If a gate fails

Do not publish to PyPI while a required TUI artifact or verification is missing. Keep the
documentation's public `latest` on the previous stable version until the new version is usable.
If a published package needs a correction, prepare a new version; do not silently replace
the code behind an existing release tag. Stop all old processes and follow the documented
session rollback procedure before downgrading a migrated installation.
