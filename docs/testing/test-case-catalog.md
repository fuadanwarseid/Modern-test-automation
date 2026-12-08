# WCPMS Test Case Catalog

## 1. Purpose

This catalog organizes the automated testing areas of the WCPMS project.
It helps contributors understand the purpose of each testing layer and
identify where new test scenarios may belong.

## 2. Existing Test Suite Overview

The project README describes the following test suite structure:

| Testing Layer | Documented Test Count | Purpose |
|---|---:|---|
| Backend unit tests | 4 | Test individual backend components |
| PostgreSQL integration tests | 3 | Verify database-related behavior |
| API contract tests | 5 | Verify API request and response contracts |
| React component tests | 6 | Verify frontend component behavior |
| Playwright E2E tests | 3 | Verify complete browser workflows |

These counts reflect the documented project structure. Verify them against
the actual test files whenever the test suite changes.

## 3. Backend Unit Testing

Purpose:
Verify individual backend components independently.

Suggested areas to review:
- Model behavior
- Business logic
- Input validation
- Error handling

## 4. PostgreSQL Integration Testing

Purpose:
Verify that backend components interact correctly with PostgreSQL.

Suggested areas to review:
- Database operations
- Record creation and retrieval
- Data relationships
- Database constraints

## 5. API Contract Testing

Purpose:
Verify that API endpoints follow their expected request and response
contracts.

Suggested areas to review:
- Valid requests
- Invalid requests
- Response structure
- HTTP status codes
- Validation errors

## 6. React Component Testing

Purpose:
Verify frontend component behavior.

Suggested areas to review:
- Component rendering
- User interactions
- Form validation
- Loading and error states

## 7. Playwright End-to-End Testing

Purpose:
Verify important workflows through a real browser.

Suggested areas to review:
- Page navigation
- User interactions
- Form submission
- Frontend and backend integration

## 8. Adding a New Test Case

Before adding a test:

1. Review the existing test files.
2. Identify the correct testing layer.
3. Check whether the scenario is already covered.
4. Use synthetic test data.
5. Write clear and descriptive test names.
6. Verify the expected result with meaningful assertions.
7. Run the relevant test suite.
8. Document any important limitations.

## 9. Maintenance

Update this catalog whenever test suites are added, removed, or reorganized.
Keep the documented counts consistent with the actual test files.
