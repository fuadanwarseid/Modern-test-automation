# Test Data Management and Test Isolation

## 1. Introduction

Reliable automated testing requires predictable test data and isolated
test environments.

This guide describes recommended practices for the WCPMS test automation
suite.

## 2. Test Database Separation

The project uses separate PostgreSQL databases for different testing
purposes.

| Database | Purpose |
|---|---|
| wcpms_test_runner | Backend database tests |
| wcpms_e2e | Browser end-to-end testing |

The test databases use disposable credentials and local development
addresses.

Never configure automated tests to use a production database.

## 3. Synthetic Test Data

All automated tests should use synthetic records.

Examples include:

- Test construction projects.
- Test materials.
- Synthetic stock movements.
- Sample progress updates.
- Sample expense records.
- Dedicated test users.

Do not include real customer information or confidential business data.

## 4. Test Isolation Rules

Each test should:

1. Prepare its required data.
2. Execute the operation being tested.
3. Verify the expected result.
4. Avoid depending on the execution order of other tests.
5. Clean up temporary data when necessary.

## 5. Database State Management

Database-backed tests should use the existing Django testing mechanisms.

Avoid sharing mutable records between unrelated tests.

Tests should not rely on records created by a previous test unless that
dependency is explicitly part of the scenario.

## 6. End-to-End Test Isolation

The browser testing environment uses a dedicated E2E database.

The documented Playwright workflow:

- Migrates the E2E database.
- Resets the test environment.
- Creates synthetic records.
- Starts the backend and frontend servers.
- Executes browser tests.
- Stops the servers.

Do not run the manual demo concurrently with Playwright because the
browser setup resets the E2E database.

## 7. Security Practices

Never commit:

- Production passwords.
- Private API tokens.
- Real customer records.
- Private database URLs.
- Personal information.

Keep local environment configuration out of version control.

Use .env.example as a reference for required settings.

## 8. Recommended Future Improvements

The team can consider:

- Reusable test-data factories.
- Explicit test cleanup strategies.
- Database isolation checks.
- Deterministic synthetic test records.
- Clear setup and teardown logging.

These improvements should be implemented only after reviewing the
existing testing utilities.

## 9. Conclusion

Consistent test data and database isolation improve reliability,
repeatability, and confidence in automated test results.
