# R29 — corrective communication and Glass workspace integration

## Scope

Restore the checked-in R28-derived Glass workspace on port 3090, with Mind
on 3091 and the existing local llama.cpp model on 8080. Keep the original
sidebar, chat, settings, appearance/theme/wallpaper/overlay controls and
browser storage keys. The existing standalone Mind lab remains a diagnostic
option. No migration of an independently modified Windows UI installation is
attempted. The separate R25 baseline and installed R28 workspace are untouched.

The new Mind settings use the existing personal settings card. Chat sessions
have distinct bounded in-memory Mind histories; they are not durable memory.
Agent execution and attachment ingestion remain unavailable in this bridge.
The Model role selector uses configured social/technical endpoints, not an
automatic model installer or a replacement for a locally customized Model Manager.

## Communication corrections

- Social R29 profile only: disable model thinking with the template option
  verified by the owner on the local runtime; raise the completion limit to
  1024. Other routes retain their original settings.
- Shorter conversational identity, style and context prompts; omit empty
  facts/history wrappers for ordinary first turns.
- Host-generated current date/time, including narrow explicit UTC-offset
  requests, and honest responses to narrow web-lookup capability queries.
  There is no web retrieval yet; do not claim that knowledge is verified.
- Keep model text non-executable, preserve the existing task/approval boundary,
  limit session count, and use a restricted loopback-only Next-to-Mind proxy.

## Run on Windows

Keep the existing verified llama.cpp listener on 8080; do not launch another
instance. Stop any old Mind or workspace process via its own terminal if it
occupies the respective port. From the R29 checkout, run:

```powershell
uv run --python 3.13 python -B -m ruiki.mind_web_r29 --social-port 8080 --social-model local --approve-local-context
```

In a separate terminal, from the same checkout:

```powershell
Set-Location .\ruiki-web
npm ci
npm run build
npm run start
```

Open http://127.0.0.1:3090, not the Mind diagnostic lab on 3091.
The old independently installed workspace should not be overwritten. Existing
appearance settings on the same origin/storage keys can be reused by the browser.
Review the explicit local-context authorization before using real personal data;
this is still the experimental synthetic-only candidate.

## Verification and limits

- Python 3.13 regression: 591 tests, 15 skipped, no failures or errors.
- R29 focused regression: 16 tests passed.
- Next.js: npm ci, typecheck and production build passed.
- Chromium: original workspace smoke passed, including appearance, sidebar,
  overlay and mobile; live Next/Mind proxy integration passed with a synthetic
  model endpoint and real worker, including clock, profile, session isolation,
  agent blocking and origin checks.
- Actual Windows deployment, custom local Model Manager integration, and
  conversational quality with the owner's GGUF were not verified by these tests.
  The owner's reported direct model request validates only the thinking option,
  not the whole new integration. No claim of human-equivalent communication,
  real retrieval, durable memory, or operational acceptance.
