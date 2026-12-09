<!-- ours -->
#### Session arena/1397c159 — first dispatch

# Kaggle upload failure — 2026-12-09T14:45:13Z

- workflow run: `48326345819` on `arena/5e07f641-google-verifiable-quantum-circ`

<!-- theirs -->
#### Session dispatch (later run) — Kaggle upload rejection

# Kaggle upload failure — 2026-12-09T15:12:21Z

- workflow run: `48332682122` on `arena/1397c159-google-verifiable-quantum-circ`
- archive: `dec6310efcbca2b7f4505b71d1caff08d3e0703b9a760afa1a1ca8c0c1833cd0`
- archive bytes: `151417397`
- selection: `n/a`

## submission_result.json
```json
(absent)
```

## upload log (last 60 lines)
```
::error::arena_submit failed: SubmissionGuardError: Kaggle REST list_submissions failed with HTTP 401
Authentication required to call the Kaggle API.

First, you will need a Kaggle account. You can sign up at
  https://www.kaggle.com/account/login

Recommended: log in with OAuth via a web-based authorization flow.
No token to manage; credentials are cached locally for you.
    kaggle auth login

If you'd rather not use OAuth, generate an API token at
  https://www.kaggle.com/settings/api  (click "Generate New Token" under "API")
and supply it to the CLI in one of these ways:

  Option A: Environment variable
    export KAGGLE_API_TOKEN=xxxxxxxxxxxxxx  # token copied from the settings UI

  Option B: API token file
    Save the token to ~/.kaggle/access_token
Authentication required to call the Kaggle API.

First, you will need a Kaggle account. You can sign up at
  https://www.kaggle.com/account/login

Recommended: log in with OAuth via a web-based authorization flow.
No token to manage; credentials are cached locally for you.
    kaggle auth login

If you'd rather not use OAuth, generate an API token at
  https://www.kaggle.com/settings/api  (click "Generate New Token" under "API")
and supply it to the CLI in one of these ways:

  Option A: Environment variable
    export KAGGLE_API_TOKEN=xxxxxxxxxxxxxx  # token copied from the settings UI

  Option B: API token file
    Save the token to ~/.kaggle/access_token
kaggle SDK introspective auth unavailable (SystemExit); configured KAGGLE_API_TOKEN directly for data-plane calls (user=kaggle-api-token-user).
arena_submit exit=1
```
