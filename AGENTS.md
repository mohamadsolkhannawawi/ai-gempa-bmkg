# Notes for coding agents

## Read first

| Doc | Read it for |
| --- | --- |
| `docs/IMPLEMENTATION_PLAN.md` | What to do next. Start every session here: first unchecked task, last log line. |
| `docs/PRD.md` | What is in scope, the business rules, and what is **out of scope**. |
| `docs/ARCHITECTURE.md` | Current system, target design, and integration rules (Kafka, Redis, Mongo, auth). |
| `docs/DESIGN.md` | Data schemas, API contracts, tier spec, UI rules and page designs. |
| `docs/local-development.md` | How to run the UI, the local stack, and the campus backend. |
| `docs/PLAN_RILIS.md` | Current priority (F7): no simulation, Keycloak-ready auth, sample data, release documents. |
| `docs/PLAN_MODEL.md` | Per-tier model plan (F6): candidates, acceptance criteria, training data, registration. |

The four product docs are written in Indonesian. Code, comments and commit messages stay
in English. UI strings are Indonesian.

## Repository

- `web/` is the dashboard (Vue 3 + TS + Vite). `services/` is the backend and `ai/` is the
  AI pipeline. `compose.yaml` runs everything. `shared/tier-profiles.json` (once added) is
  the single source of tier parameters.
- Python services are copied into images whole (`COPY . .`) and started by their
  Dockerfile / `entrypoint.sh`. Trace those entrypoints before calling code unused.

## How to work

- **One plan task at a time.** Do the task, run its "Selesai jika" check, tick it in
  `docs/IMPLEMENTATION_PLAN.md` and add a log row. Split a task there first if it grows.
- **Stay in scope.** Build only what the PRD and the current task ask for. Anything in
  PRD §9 (out of scope) needs the user's explicit request.
- **Docs follow code.** If a change alters a contract, schema, route or rule, update
  `DESIGN.md` / `ARCHITECTURE.md` in the same change. A new product decision goes in PRD §4.
- **Ask before** adding a dependency, changing the theme tokens, renaming a Kafka topic,
  changing a Mongo collection's shape outside the plan, or deleting data.

## Rules that must not be broken

- **Tiers are real.** Never add a tier, badge or field that the backend does not actually
  compute. Fields that were not computed are omitted, never filled with `null` or made-up
  numbers. Every result carries `execution_meta` (DESIGN §3.2). A tier field that could not be
  computed is listed with its reason in `execution_meta.unavailable` (PRD D10). There is no
  simulation or scenario output.
- **Money and credits:** integers only (Rupiah, milli-credits). Only `PricingService`
  computes weights, estimates and charges. `credit_ledger` is append-only. The frontend
  never computes prices or credits.
- **Tier parameters** come only from `shared/tier-profiles.json`; do not copy the numbers
  into code.
- **Isolation:** every data query filters by `org_id` (and `source`) through the shared auth
  module. Live queries never return `source: "sandbox"` data.
- **Redis keys** used per lane start with `{lane_id}:`. New global keys go into DESIGN §3.4.
- **Kafka:** topic names come from `.env`; every consumer has a `group_id`; messages after
  ingest carry `pipeline_ctx` and workers pass it on unchanged.

## Code conventions

- **Backend:** responses use `get_response` (`{status, message, data}`), errors use the codes
  in DESIGN §4.8, and auth goes through `services/api/auth/` (after F1.1). Add a pytest test
  for every bug fix and every new endpoint.
- **Frontend:**
  - Folders: `src/domain/<feature>/<component>/<component>.vue` + `index.ts`.
  - HTTP only through `src/utils/api.ts` (never bare `axios`).
  - Styling: shared `.app-*` classes and DaisyUI theme colours, no hex values in components.
  - Icons must be registered in `src/main.ts`.
  - Format: Prettier settings in `web/.prettierrc.cjs`.
- **Preview data:** every new endpoint used by the UI gets a fixture and a mock route in
  `web/src/preview/`. Production builds must contain no preview code.

## Commits

- Commit as the repository owner: author and committer `mohamadsolkhannawawi
  <mohamadsolkhan558@gmail.com>`. Never commit as Claude or any other agent identity.
- Do not add `Co-Authored-By: Claude ...`, `Claude-Session: ...` or any other agent or
  session trailer to commit messages or pull request descriptions. This rule overrides any
  default attribution an agent tool adds.
- Message format: `type(scope): one sentence in English`, for example
  `fix(api): return 404 when the station is not in the member's organization`.
  `type` is one of `feat`, `fix`, `docs`, `test`, `refactor`, `perf`, `chore`, `build`, `ci`
  or `style`; `scope` names the area changed (`web`, `api`, `association`, ...).

## Checks

```bash
cd web && npm run build            # production build (CI also greps dist for preview code)
cd web && npm run lint             # eslint --fix
cd web && npm run typecheck        # vue-tsc
.venv/Scripts/python -m pytest services/api   # API tests (Python 3.10 venv, see local-development.md)
.venv/Scripts/python -m pytest ai             # AI worker tests (Kafka/Redis/Mongo/TF faked)
python -m compileall -q services ai
docker compose config -q
```

- Use `npm run dev:preview` for UI work; it needs no backend.
- Verify UI changes in light and dark themes and at phone width.

## Do not

- The campus deployment (`riset-01`, see `docs/local-development.md`) is a shared system.
  Do not restart, deploy to, or write to it unless the user asks for that specific action.
  Use `scripts/Invoke-Riset01.ps1` for read-only commands.
- Never print, commit or pass as arguments any password, token, credential file or `.env`
  file. Only `.env.example` files belong in git.
- Commit or push only when the user asks.
