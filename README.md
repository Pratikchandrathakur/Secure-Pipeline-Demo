# Secure-Pipeline-Demo

[![Secure Pipeline](https://github.com/Pratikchandrathakur/Secure-Pipeline-Demo/actions/workflows/secure-pipeline.yml/badge.svg)](https://github.com/Pratikchandrathakur/Secure-Pipeline-Demo/actions/workflows/secure-pipeline.yml)
[![Secrets: AuditBot](https://img.shields.io/badge/secrets-AuditBot-3775A9)](https://pypi.org/project/auditbot/)
[![SAST: Semgrep](https://img.shields.io/badge/SAST-Semgrep-2B2B2B)](https://semgrep.dev/)
[![Signed: Sigstore Cosign](https://img.shields.io/badge/signed-Sigstore%20Cosign-6E40C9)](https://docs.sigstore.dev/)

A **shift-left CI/CD reference pipeline** for GitHub Actions. Every push and pull request must pass secret detection, static analysis and tests before anything is built, and every release artifact is **signed keylessly** with Sigstore Cosign, so there are no signing keys to leak.

The code in `src/` is a deliberately small HTTP service. It is only there so the pipeline has something real to scan, test, build, containerize and sign. Copy `.github/workflows/secure-pipeline.yml` into your own repository to reuse the pipeline.

---

## Pipeline

```text
push / pull request
        │
        ├── secrets ──── AuditBot (from PyPI) ─── SARIF → GitHub code scanning
        ├── sast ─────── Semgrep (python, security-audit, dockerfile) ─── SARIF → code scanning
        └── test ─────── pytest
                │
        all three must pass
                │
        build-and-sign
          ├── python -m build          (wheel + sdist)
          ├── docker build + smoke test (non-root image, /health check)
          ├── cosign sign-blob          (keyless, GitHub OIDC → Sigstore certificate)
          └── cosign verify-blob        (identity pinned to this repository's workflow)
```

| Stage | Tool | Fails the build when |
|---|---|---|
| Secret detection | [AuditBot](https://github.com/Pratikchandrathakur/AuditBot) | A high or critical secret is found (API keys, private keys, tokens, high-entropy credentials) |
| SAST | [Semgrep](https://semgrep.dev/) | Any rule in `p/python`, `p/security-audit` or `p/dockerfile` matches |
| Tests | pytest | Any test fails |
| Build | `python -m build`, Docker | The package or image fails to build, or the container fails its health check |
| Signing | [Sigstore Cosign](https://docs.sigstore.dev/) | An artifact cannot be signed or its signature does not verify |

Findings from AuditBot and Semgrep are uploaded as SARIF, so they appear under **Security → Code scanning** on the repository.

## Security design

- **Least-privilege tokens:** the workflow defaults to `contents: read`. Jobs request `security-events: write` (to upload SARIF) or `id-token: write` (for keyless signing) only where needed.
- **No long-lived secrets:** signing uses GitHub's OIDC token to get a short-lived Sigstore certificate. Nothing needs to be stored in repository secrets.
- **Gated signing:** `build-and-sign` depends on all three checks, so an artifact that failed a scan is never signed. Pull requests are built and smoke-tested but not signed.
- **Hardened container:** slim base image, non-root user (UID 10001), health check, no build cache left in the image.
- **Secure service defaults:** HTML-escaped output, length-limited input, and `X-Content-Type-Options`, `X-Frame-Options` and `Content-Security-Policy` headers on every response.

## Verify a signed artifact

Download the `signed-dist` artifact from a successful run on `main`, then:

```bash
cosign verify-blob secure_pipeline_demo-0.1.0-py3-none-any.whl \
  --bundle secure_pipeline_demo-0.1.0-py3-none-any.whl.sigstore.json \
  --certificate-identity-regexp "^https://github.com/Pratikchandrathakur/Secure-Pipeline-Demo/" \
  --certificate-oidc-issuer "https://token.actions.githubusercontent.com"
```

`Verified OK` proves the file was built by this repository's workflow and has not been modified since.

## Run locally

```bash
pip install -e ".[dev]"
pytest -v

pip install auditbot
auditbot scan . --fail-on high

secure-pipeline-demo            # serves on http://127.0.0.1:8080
curl http://127.0.0.1:8080/health
```

Or with Docker:

```bash
docker build -t secure-pipeline-demo .
docker run --rm -p 8080:8080 secure-pipeline-demo
```

## Roadmap

- [x] Secret detection gate (AuditBot) with SARIF upload
- [x] SAST gate (Semgrep) with SARIF upload
- [x] Keyless artifact signing and verification (Cosign)
- [ ] Container image scanning (Trivy) and SBOM generation (Syft)
- [ ] Push and sign the container image in GHCR
- [ ] SLSA build provenance attestations

## Related projects

- [AuditBot](https://github.com/Pratikchandrathakur/AuditBot): the secret scanner and AI-agent guardrail used in the `secrets` stage
- [Iron-Infra](https://github.com/Pratikchandrathakur/Iron-Infra): hardened infrastructure-as-code to deploy workloads like this one

## License

[Apache-2.0](LICENSE)
