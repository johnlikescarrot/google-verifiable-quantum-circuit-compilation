# Secret scan of this dataset (2026-11-10)

## Method

1. **By file name** (before copying): credential files were never copied: `.modal.toml`, `kaggle.json`, `token.json`, `auth.json`, `credentials*`, keys (`*.pem`, `id_rsa*`, `id_ed25519*`, `*.key`), `.netrc`, `.git-credentials`, env files with keys, shell and Python histories, and the `.ssh`, `.config`, `.codex`, `.kaggle`, `.secrets` directories (all listed in `EXCLUDED.tsv`).
2. **By content**, over every staged file, including inside `.xz`, `.gz`, `.tar*` and `.zip` members:
   * an exact match against every credential the team actually used (cloud, GitHub, Modal, Hugging Face, Google and Codex tokens, held in memory only), plus the team's personal e-mail address;
   * generic token shapes: GitHub (`ghp_`/`github_pat_`), `sk-...` API keys, AWS access keys, private-key blocks, Modal `ak-`/`as-` tokens, Google OAuth tokens, URLs with embedded credentials, `sshpass -p` passwords.
3. Known secrets were replaced in place by `[REDACTED-SECRET]` (Novita sandbox/template ids by `[novita-id]`), the e-mail address by `[email removed]`; `INDEX.tsv` sizes and hashes were updated. Every generic-pattern hit was reviewed by hand.
4. The dataset was then **scanned again** from scratch.

## First pass: what was found

| category | occurrences | files |
|---|---:|---:|
| known API key from an env file | 4 | 1 |
| known Novita sandbox/template id (not a credential; redacted as a precaution) | 11 | 1 |

## Second pass (after redaction)

| category | occurrences | files |
|---|---:|---:|
| (none) | 0 | 0 |

Known secrets or the e-mail address remaining after redaction: **0**.

## Notes
* The only hits were in the lead's `common/lead_workspace/EXPERIMENT_LOG.md`: 4 occurrences of cloud-sandbox API keys and 11 sandbox or
  template identifiers, recorded while orchestrating. All were replaced in place before publication. No generic-pattern hits occurred.
* The scan also covered the compressed full-archive inventories in `full_archive_index/` (decompressed in memory).
* **Pseudonymized account names.** Personal account names were replaced everywhere, in file contents, file names and the full-archive
  inventories, by neutral labels: Modal profiles `modal-profile-1/2/3`, GitHub/Hugging Face accounts `github-account-A..E` and
  `account-1/2`, the workstation `WS` (`/home/user`). Agent names (Sol-A, Sol-B, Sol-C, Michael, luna, ...) are kept.
* This report's own method text (which mentions `sshpass -p`) matches the sshpass pattern; that self-match is not counted above.
