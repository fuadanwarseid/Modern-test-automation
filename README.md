# WCPMS test automation | SEng 532

This standalone assessment artifact exercises **Site Progress**, **Material Stock**, and **Budget-Controlled Expenses** from the Web-Based Construction Project Management System. It retains the workflow rules, React interactions and independent HTTP expectations needed for the assignment. It does not need the private application, a production account, any cloud service, or real project data.

| Suite | What it exercises | Entry point |
|---|---|---|
| Backend unit (4) | Date and progress bounds, stock threshold, decimal expense validation | `backend/tests/unit/` |
| PostgreSQL integration (3) | Persisted progress, stock movements with alerts, approval and confirmed spend | `backend/tests/integration/` |
| API contract (5) | Status, JSON Schema, decimal serialization, role and tenant errors | `backend/tests/contract/` |
| React component (6) | Zero-percent input and role gating, stock-out payload, expense cancel/retry | `frontend/src/pages/*.test.jsx` |
| Chromium end-to-end (3) | Sign-in and real-stack progress, stock and expense journeys | `frontend/e2e/` |

## Setup

Install Python 3.12, Node.js 22 with npm, and Docker with Compose v2. Run these commands from the repository root. The provided PostgreSQL 16 container binds to `127.0.0.1:55432` with disposable credentials. If using local PostgreSQL instead, create empty `wcpms_test_runner` and `wcpms_e2e` databases and use a test-only role with `CREATEDB`; change the port and credentials in the URLs accordingly.

**Bash (Linux/macOS)**

```bash
docker compose -f compose.test.yml up -d --wait
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements-test.txt
set -a; source ./.env.example; set +a
export WCPMS_PYTHON="$PWD/.venv/bin/python"
(cd frontend && npm ci && npx playwright install chromium)
```

On a Linux machine missing Chromium system libraries, use `npx playwright install --with-deps chromium` from `frontend/` instead.

**Windows PowerShell**

```powershell
docker compose -f compose.test.yml up -d --wait
py -3.12 -m venv .venv
$env:WCPMS_PYTHON = (Resolve-Path .\.venv\Scripts\python.exe).Path
& $env:WCPMS_PYTHON -m pip install -r backend/requirements-test.txt
$env:TEST_DATABASE_URL = 'postgresql://wcpms_test:wcpms_test@127.0.0.1:55432/wcpms_test_runner'
$env:WCPMS_E2E_DATABASE_URL = 'postgresql://wcpms_test:wcpms_test@127.0.0.1:55432/wcpms_e2e'
Push-Location frontend
npm.cmd ci
npx.cmd playwright install chromium
Pop-Location
```

`.env.example` lists the exported settings; Django does not load `.env` files automatically. The backend unit and component suites do not connect to a database, but the Django settings still require a valid local test URL. Never put a non-test database or production data at those addresses.

## Run Tests and Coverage

Run the backend commands from `backend/`. In PowerShell, replace `python` with `& $env:WCPMS_PYTHON` if the virtualenv is not active.

```bash
python manage.py makemigrations --check --dry-run
python manage.py migrate --noinput
python manage.py test tests.unit --noinput
python manage.py test tests.integration --noinput
python manage.py test tests.contract --noinput
python -m coverage run manage.py test tests --noinput
python -m coverage report
python -m coverage html
python -m coverage xml
```

Django creates and drops `test_wcpms_test_runner` for database tests. Backend HTML and XML go to `.tmp/coverage/`. Coverage is scoped to `apps.projects`, `apps.materials`, and `apps.budget`, excluding app configuration and migrations. To export the provider schema, run `python manage.py spectacular --validate --file ../.tmp/openapi.generated.yaml` after creating `.tmp/` at the repository root. Runtime expectations in `backend/tests/contract/expectations.json` are independent of that schema.

Run the frontend commands from `frontend/` (`npm.cmd` on Windows if needed):

```bash
npm run test:unit -- --coverage
npm run build
npm run test:e2e
```

Frontend coverage HTML and Cobertura XML go to `frontend/coverage/`. The browser run installs no dependencies itself; it migrates and flushes `wcpms_e2e`, seeds synthetic records per attempt, starts Django on `58000` and Vite on `55173`, then stops both servers. Leave these ports free and do not run the manual demo concurrently. See `frontend/playwright-report/` and `frontend/test-results/`. To discard the Compose databases, run `docker compose -f compose.test.yml down -v` from the root.

On pushes and pull requests, `.github/workflows/test-automation.yml` runs backend, frontend, and Playwright jobs and publishes coverage/browser artifacts. The coverage checks require tests and nonempty reports; no percentage floor is claimed. A workflow definition is not a passing hosted run.

## Run the Manual Demo

In a separate shell, point `TEST_DATABASE_URL` at the disposable browser database (Bash: `export TEST_DATABASE_URL="$WCPMS_E2E_DATABASE_URL"`; PowerShell: `$env:TEST_DATABASE_URL = $env:WCPMS_E2E_DATABASE_URL`). From `backend/`, run:

```bash
python manage.py migrate --noinput
python manage.py seed_e2e --reset
python manage.py seed_e2e --namespace e2e-demo00000001
python manage.py runserver 127.0.0.1:58000 --noreload
```

From `frontend/` in a second shell, run `npm run dev`. Visit `http://127.0.0.1:55173/login` and use the synthetic engineer and finance accounts, project ID and material name printed by the seed command. See the [presentation outline](docs/PRESENTATION_OUTLINE.md) for the walkthrough. Stop both servers before starting Playwright; its setup resets the demo database..

## Report and Evidence

- [Final report (PDF)](docs/SEng532_Modern_Test_Automation_Final_Report.pdf) and [editable manuscript](docs/SEng532_Modern_Test_Automation_Final_Report.md). To rebuild the PDF, install `fpdf2==2.8.7` and Times New Roman or Liberation Serif, then run `python docs/render_seng532_report.py`.
- [Phase 1 scope and evaluation plan](docs/TEST_AUTOMATION_PHASE_1.md) and [run evidence template](docs/testing/evidence-template.md).
- The original private working-tree evidence and standalone test results are different scopes. Do not compare coverage percentages across them as if they were before/after measurements.
- The extracted WCPMS source and report are course assessment materials. No open-source license was supplied for the project's own code. Confirm the team's distribution permission before publishing publicly; dependencies retain their upstream licenses.
