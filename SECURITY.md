# Security policy

## Reporting a vulnerability

Please use GitHub's **private vulnerability reporting** (Security → Report a vulnerability) instead
of a public issue. I answer within a week.

## What this project protects

- **Data integrity.** Every downloaded file is pinned by SHA-256 (`data/SHA256SUMS`); `triage verify`
  stops the pipeline if a source changed under us.
- **No secrets.** The pipeline uses no paid API and no token. The only setting (`OLLAMA_HOST`) lives in
  `.env`, which git ignores. Secret scanning and push protection are on.
- **Supply chain of the code.** Dependencies are pinned in `uv.lock` and installed with `--locked`;
  Dependabot proposes updates monthly; CodeQL scans Python, JavaScript and the workflows.
- **The dashboard** inserts every string from the data with `textContent`, never `innerHTML`, and the
  embedded JSON escapes `</` so data cannot close the script tag.
