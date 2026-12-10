# QuantCloud PaaS

QuantCloud PaaS is the self-hosted deployment platform for Quantrinity apps, served at
[cloud.quantrinity.in](https://cloud.quantrinity.in). It deploys applications, databases and
services to servers you control over SSH.

This repository is a fork of [Coolify](https://github.com/coollabsio/coolify) by coolLabs, licensed
under the Apache License 2.0. QuantCloud PaaS is not affiliated with or endorsed by coolLabs or the
Coolify project. See [NOTICES.txt](./NOTICES.txt) for attribution and the list of fork changes.

## Status

| Area | Status |
| --- | --- |
| Deploying apps, databases and services (upstream Coolify engine) | Available, unchanged from upstream |
| QuantCloud branding in docs and repository metadata | Done (this fork) |
| QuantCloud branding in the web UI, emails and installer | Planned. The UI still shows "Coolify" |
| QuantID single sign-on (OIDC, issuer `https://id.quantmail.in/oidc`) | Planned. Not wired into the code |
| Quantrinity app presets and templates | Planned |
| ADR-023 image license policy in CI | Added (`.github/workflows/quant-ci.yml`) |

Internal names stay as upstream: PHP namespaces, routes, container names (`coolify`, `coolify-db`,
`coolify-redis`), Docker images and `/data/coolify` paths. Keeping them lets the fork merge upstream
changes without conflicts.

## Ports

The values come from `docker-compose.prod.yml` and are recorded in
[REPO_MANIFEST.json](./REPO_MANIFEST.json).

| Purpose | Host port | Container port | Override |
| --- | --- | --- | --- |
| Web UI and API | 8000 | 8080 | `APP_PORT` |
| Realtime (WebSocket) | 6001 | 6001 | `REVERB_PORT` / `SOKETI_PORT` |
| Terminal | 6002 | 6002 | none |

## Get started

QuantCloud PaaS has no installer of its own yet. The upstream installation guide applies:
[Start with self-hosted](https://coolify.io/docs/start-with-self-hosted). Review
[scripts/install.sh](./scripts/install.sh) before you run it. Note that the upstream installer pulls
upstream Coolify images, not images built from this fork.

### Quantrinity settings (planned)

[.env.quantrinity.example](./.env.quantrinity.example) lists the QuantID OIDC settings the
integration will use. The application does not read them yet. Keep client secrets in the instance
`.env` or a secret store, never in the repository.

## CI checks for this fork

`.github/workflows/quant-ci.yml` runs on pushes and pull requests:

- `REPO_MANIFEST.json` must be valid JSON with the required keys.
- `LICENSE` and `NOTICES.txt` must exist.
- No compose file may reference `minio/minio`, `grafana/grafana`, `hashicorp/vault`, or a `redis`
  tag of 7.4 or later (ADR-023). The check covers the root `docker-compose*.yml` files and the
  service templates in `templates/compose`. Floating redis tags such as `redis:7` are warnings.
  The logic is in `.github/scripts/quant_policy_check.py`.
- `composer validate --no-check-publish`.

The upstream templates currently contain images that violate ADR-023 (for example
`templates/compose/grafana.yaml`, `templates/compose/vault.yaml` and templates that use
`redis:8-alpine`), so the policy job fails until those templates are removed or pinned. Run
`python .github/scripts/quant_policy_check.py` locally to list them.

## Development

Development follows upstream: see [CONTRIBUTING.md](./CONTRIBUTING.md) and the
`docker-compose.dev.yml` stack. The upstream documentation at [coolify.io/docs](https://coolify.io/docs)
describes the features this fork inherits.

## License

Apache License 2.0. See [LICENSE](./LICENSE) (unchanged from upstream) and [NOTICES.txt](./NOTICES.txt).
