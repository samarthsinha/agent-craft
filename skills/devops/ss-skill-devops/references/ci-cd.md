# CI/CD

Checked December 2026. Action versions and platform defaults change often; look them up before copying.

## Contents
- A hardened workflow
- Pinning
- Untrusted code and input
- Cloud access with OIDC
- Other CI systems
- Release strategies
- Speed

## A hardened workflow

GitHub Actions. It builds once, and every environment deploys the same digest.

```yaml
name: ci
on:
  pull_request:
  push:
    branches: [main]

permissions: {}

concurrency:
  group: ci-${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}

jobs:
  test:
    runs-on: ubuntu-24.04
    timeout-minutes: 15
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - uses: actions/setup-java@d1374f8ac74474200d16ef8ecee22c7ae7a51880 # v6.3.0
        with:
          distribution: temurin
          java-version: "25"
      - run: ./mvnw --batch-mode verify

  image:
    if: github.event_name == 'push'
    needs: test
    runs-on: ubuntu-24.04
    timeout-minutes: 15
    permissions:
      contents: read
      packages: write
      id-token: write
      attestations: write
    outputs:
      digest: ${{ steps.build.outputs.digest }}
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - uses: docker/setup-buildx-action@f87e5991a6d7451dcb8d9637bfbc97413f497069 # v4.4.1
      - uses: docker/login-action@8aa5831fb8d48d8f76594c7ddde61ae58019f550 # v4.8.0
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ github.token }}
      - id: build
        uses: docker/build-push-action@c3c9e263c25d99ce0380d002d59b67737d91b0dc # v7.4.0
        with:
          push: true
          tags: ghcr.io/acme/orders:${{ github.sha }}
      - uses: actions/attest-build-provenance@4d101475d8b20a2381f78447822ac1eab6504dd8 # v4.2.2
        with:
          subject-name: ghcr.io/acme/orders
          subject-digest: ${{ steps.build.outputs.digest }}
          push-to-registry: true

  production:
    needs: image
    runs-on: ubuntu-24.04
    timeout-minutes: 20
    environment: production
    concurrency:
      group: deploy-production
      cancel-in-progress: false
    permissions:
      contents: read
      id-token: write
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - uses: aws-actions/configure-aws-credentials@789683517d297d8e6dae7a179e3ab5483a61a739 # v6.3.3
        with:
          role-to-assume: arn:aws:iam::111122223333:role/orders-deploy
          aws-region: eu-west-1
      - run: ./scripts/deploy.sh "ghcr.io/acme/orders@${DIGEST}"
        env:
          DIGEST: ${{ needs.image.outputs.digest }}
```

What matters here:

- `permissions: {}` at the top, then only what each job needs.
- `persist-credentials: false` keeps the token out of the checkout, where later steps could read it.
- `environment: production` carries the required reviewers and the branch rule. Configure both in the repository settings; the YAML alone doesn't protect anything.
- Values reach scripts through `env`, never by expanding `${{ }}` inside `run`.
- `./scripts/deploy.sh` is a placeholder for the project's deploy. It must wait for the rollout and exit non-zero when it fails.
- An attestation only helps if something verifies it before deploying, such as an admission policy or `gh attestation verify`.

Add a staging job and a smoke test between `image` and `production` where staging exists.

## Pinning

A tag can be moved to malicious code, which has happened to widely used actions. Choose one:

- **Workflow lockfile** (generally available since October 2026): `gh actions-lock` generates `.github/workflows/actions.lock`, which also covers the actions your actions use. GitHub recommends this over pinning by hand. Reusable workflows aren't covered, so still pin those to a full commit SHA.
- **Full commit SHA** with the version in a comment, as above. Check that the SHA belongs to the action's own repository and not a fork.

In both cases let a bot open update pull requests, and wait a few days before taking a brand-new release.

## Untrusted code and input

- A pull request title, branch name, issue body or commit message is attacker-controlled. `run: echo "${{ github.event.pull_request.title }}"` is command injection.
- `pull_request` from a fork has no secrets and a read-only token. Keep it so.
- `pull_request_target` runs with the base repository's privileges. Never check out or run the pull request's code in it. Since 2 December 2026 GitHub blocks it by default in affected public repositories unless a policy allows it. Don't restore the old behaviour just to make a workflow pass.
- `workflow_run` can have the same problem: treat artifacts from an untrusted run as untrusted data.
- Don't run public pull requests on self-hosted runners. Use runners that are discarded after each job.
- Caches are shared between jobs. Don't restore a cache in a release job if untrusted code could have written it.

## Cloud access with OIDC

The trust policy is the control, so match the exact subject. A wildcard such as `repo:acme/*` lets any repository or branch in the organisation deploy.

The subject format on GitHub depends on the repository:

| Repository | Subject for a job with `environment: production` |
|---|---|
| Created before 15 July 2026, not opted in | `repo:acme/orders:environment:production` |
| Created, renamed or transferred after that, or opted in | `repo:acme@123456/orders@456789:environment:production` |

The numeric IDs stop somebody who re-registers a deleted name from inheriting access. If a role that used to work is refused after a rename or transfer, check this first. The Terraform for the role is in [infrastructure-as-code.md](infrastructure-as-code.md).

## Other CI systems

The same design applies. In GitLab CI: `id_tokens` for OIDC, protected environments and variables, `include` pinned to a commit, `resource_group` to serialise deploys, `interruptible: true` only on test jobs, and `rules` rather than `only`. In Jenkins: ephemeral agents, pipeline from version control, and credentials bound per folder.

## Release strategies

| Strategy | Use when |
|---|---|
| Rolling | Default. Versions are compatible with each other |
| Canary | Enough traffic to compare error rate and latency, with automatic abort |
| Blue/green | You need an instant switch back, and can pay for double capacity |
| Feature flag | Separating deploy from release, or turning on per customer |

Rolling back code doesn't roll back data. Expand and contract keeps it possible:

1. Add the new nullable column. Old code ignores it.
2. Deploy code that writes both and reads the old one. Backfill in batches.
3. Deploy code that reads the new one.
4. In a later release, after the rollback window, stop writing the old column and then drop it.

Run migrations as a separate step before the rollout, not at start-up in every replica.

With GitOps, CI ends by committing the new digest to a configuration repository, and a controller such as Argo CD or Flux applies it. CI then needs no cluster access. Roll back by reverting the commit.

## Speed

Measure each step first. The usual gains, in order: parallel jobs, a working dependency cache, container layer order, splitting the slowest test suite by timing, and running only what a change affects in a monorepo. Don't get speed by skipping checks on the main branch.
