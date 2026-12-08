# Contributing to WCPMS Test Automation

Thank you for contributing to the WCPMS Modern Test Automation project.

## 1. Development Requirements

- Python 3.12
- Node.js 22 and npm
- Docker Desktop with Docker Compose v2
- Git
- Chromium through Playwright

## 2. Project Setup

Start the disposable PostgreSQL test databases:

```powershell
docker compose -f compose.test.yml up -d --wait
```

Create a Python virtual environment:

```powershell
py -3.12 -m venv .venv
```

Configure Python:

```powershell
$env:WCPMS_PYTHON = (Resolve-Path .\.venv\Scripts\python.exe).Path
```

Install backend dependencies:

```powershell
& $env:WCPMS_PYTHON -m pip install -r backend/requirements-test.txt
```

Configure test database URLs:

```powershell
$env:TEST_DATABASE_URL = 'postgresql://wcpms_test:wcpms_test@127.0.0.1:55432/wcpms_test_runner'
$env:WCPMS_E2E_DATABASE_URL = 'postgresql://wcpms_test:wcpms_test@127.0.0.1:55432/wcpms_e2e'
```

Install frontend dependencies:

```powershell
Push-Location frontend
npm.cmd ci
npx.cmd playwright install chromium
Pop-Location
```

## 3. Running Tests

Run backend tests from the backend directory:

```powershell
cd backend
& $env:WCPMS_PYTHON manage.py test tests.unit --noinput
& $env:WCPMS_PYTHON manage.py test tests.integration --noinput
& $env:WCPMS_PYTHON manage.py test tests.contract --noinput
cd ..
```

Run frontend tests:

```powershell
cd frontend
npm.cmd run test:unit
npm.cmd run build
npm.cmd run test:e2e
cd ..
```

## 4. Branch Naming

Use descriptive branch names:

- feature/ for new functionality
- test/ for new test scenarios
- fix/ for bug fixes
- docs/ for documentation improvements

## 5. Test Contribution Guidelines

- Write descriptive test names.
- Keep tests independent and repeatable.
- Use synthetic test data.
- Never use production credentials or real project data.
- Include positive and negative test scenarios.
- Verify expected results with meaningful assertions.
- Avoid modifying unrelated application functionality.

## 6. Commit Message Convention

Use clear commit messages:

- test: add validation scenarios
- fix: correct test setup
- docs: improve testing documentation
- ci: improve automation workflow

Each commit should represent one logical change.

## 7. Pull Request Checklist

Before opening a pull request:

- Review your changes.
- Run relevant tests.
- Check for formatting errors.
- Explain the purpose of the contribution.
- Include test execution evidence.
- Identify any known limitations.

## 8. Security and Test Data

Never commit passwords, API keys, production database credentials,
personal information, or real construction project records.

Use disposable databases and synthetic test data.

Keep local environment configuration out of version control.

Thank you for helping improve the WCPMS test automation project.
