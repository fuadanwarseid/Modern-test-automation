import json
from pathlib import Path

from django.test import TestCase
from jsonschema import Draft202012Validator
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from tests.fixtures import REPORT_DATE, create_worksite

DEFINITIONS = json.loads(Path(__file__).with_name("expectations.json").read_text(encoding="utf-8"))["$defs"]


class WorkflowApiContractTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.site = create_worksite("contract")

    def api(self, user=None):
        client = APIClient()
        if user is not None:
            client.credentials(HTTP_AUTHORIZATION=f"Bearer {AccessToken.for_user(user)}")
        return client

    def post(self, path, data, user=None):
        return self.api(user).post(f"/api/v1/{path}", data, format="json")

    def assert_schema(self, body, schema):
        validator = Draft202012Validator(
            {"$defs": DEFINITIONS, "$ref": f"#/$defs/{schema}"},
            format_checker=Draft202012Validator.FORMAT_CHECKER,
        )
        validator.validate(body)

    def assert_response(self, response, status, schema):
        self.assertEqual(response.status_code, status, response.content)
        self.assertEqual(response.headers["Content-Type"].split(";", 1)[0], "application/json")
        body = response.json()
        self.assert_schema(body, schema)
        return body

    def assert_error(self, response, status, code, field=None):
        error = self.assert_response(response, status, "errorResponse")["error"]
        self.assertEqual(error["error_code"], code)
        if field:
            messages = error["details"][field]
            self.assertIsInstance(messages, list)
            self.assertTrue(messages and all(isinstance(message, str) and message for message in messages))

    def test_progress_response_matches_consumer_fields(self):
        request = {"percent_complete": 40.25, "report_date": REPORT_DATE.isoformat(), "narrative": "Forms ready"}
        self.assert_schema(request, "progressRequest")
        response = self.post(f"projects/{self.site.project.pk}/record-progress/", request, self.site.engineer)
        body = self.assert_response(response, 201, "progressResponse")
        self.assertEqual(body["project"], self.site.project.pk)
        self.assertEqual(body["percent_complete"], "40.25")
        self.assertEqual(body["report_date"], request["report_date"])
        self.assertEqual(body["narrative"], request["narrative"])
        listing = self.api(self.site.engineer).get("/api/v1/projects/progress/", {"project": self.site.project.pk})
        self.assertEqual(listing.status_code, 200, listing.data)
        self.assertEqual(listing.json()["results"], [body])

    def test_progress_errors_distinguish_validation_and_access(self):
        path = f"projects/{self.site.project.pk}/record-progress/"
        valid = {"percent_complete": 40, "report_date": REPORT_DATE.isoformat()}
        self.assert_error(self.post(path, {**valid, "percent_complete": 101}, self.site.engineer),
                          400, "invalid", "percent_complete")
        self.assert_error(self.post(path, valid, self.site.finance), 403, "permission_denied")
        self.assert_error(self.post(path, valid, self.site.outsider), 404, "not_found")
        self.assert_error(self.post(path, valid), 401, "not_authenticated")

    def test_stock_out_contract_preserves_ids_and_decimal_quantity(self):
        path = "materials/movements/"
        request = {"material": self.site.material.pk, "project": self.site.project.pk,
                   "movement_type": "out", "quantity": "7.00"}
        self.assert_schema(request, "stockOutRequest")
        response = self.post(path, request, self.site.engineer)
        body = self.assert_response(response, 201, "stockOutResponse")
        self.assertEqual({key: body[key] for key in request}, request)

    def test_stock_out_errors_distinguish_input_and_business_rule(self):
        path = "materials/movements/"
        request = {"material": self.site.material.pk, "movement_type": "out", "quantity": "7.00"}
        engineer = self.site.engineer
        self.assert_error(self.post(path, request, engineer), 400, "invalid", "project")
        request["project"] = self.site.project.pk
        self.assert_error(self.post(path, {**request, "quantity": "0.00"}, engineer), 400, "invalid", "quantity")
        self.assert_error(self.post(path, {**request, "quantity": "20.00"}, engineer), 400, "business_rule_error")
        self.assert_error(self.post(path, request, self.site.finance), 403, "permission_denied")

    def test_budget_contract_requires_approval_and_confirmation(self):
        site = self.site
        approval_path = f"budget/plans/{site.plan.pk}/approve/"
        self.assert_error(self.post(approval_path, {}, site.engineer), 403, "permission_denied")
        approval = self.assert_response(self.post(approval_path, {}, site.finance), 200, "approvalResponse")
        self.assertEqual(approval["id"], site.plan.pk)
        self.assertEqual(approval["approved_by"], site.finance.pk)

        request = {"project": site.project.pk, "amount": "1100.00", "expense_date": REPORT_DATE.isoformat(),
                   "force": False}
        self.assert_schema(request, "expenseRequest")
        self.assert_error(self.post("budget/expenses/", request, site.finance), 400, "budget_confirmation_required")
        confirmed = {**request, "force": True}
        self.assert_schema(confirmed, "expenseRequest")
        body = self.assert_response(self.post("budget/expenses/", confirmed, site.finance), 201, "expenseResponse")
        self.assertEqual(body["project"], site.project.pk)
        self.assertEqual(body["amount"], request["amount"])
        self.assertEqual(body["expense_date"], request["expense_date"])
