#!/usr/bin/env python3
"""Offline negative cases for the read-only master protection audit."""
import importlib.util
import io
import urllib.error
import unittest
from unittest.mock import patch
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[2] / "scripts/audit-master-required-checks.py"
spec = importlib.util.spec_from_file_location("master_checks_audit", SOURCE)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class MasterRequiredChecksAuditTests(unittest.TestCase):
    @staticmethod
    def effective(contexts):
        return [{"type": "required_status_checks", "ruleset_id": 26230392,
                 "parameters": {"required_status_checks": [{"context": c} for c in contexts]}}]

    def test_effective_branch_rules_prove_checks_without_classic_protection(self):
        result = audit.evaluate(None, [], self.effective(sorted(audit.REQUIRED)))
        self.assertTrue(result["verified"])
        self.assertEqual(result["verified_sources"], ["effective_branch_rules"])
        self.assertEqual(result["observed_classic_contexts"], [])
        self.assertEqual(result["missing_classic_contexts"], sorted(audit.REQUIRED))
        self.assertEqual(result["missing_effective_contexts"], [])
        self.assertEqual(result["scope"], "required_checks_only_not_full_merge_protection")

    def test_partial_or_malformed_effective_rules_do_not_prove_checks(self):
        for rules in (None, {}, [None], self.effective(["unit-runtime"]),
                      [{"type": "required_status_checks", "parameters": []}],
                      [{"type": "required_status_checks", "parameters": {
                          "required_status_checks": "unit-runtime"}}],
                      [{"type": "required_status_checks", "parameters": {
                          "required_status_checks": ["unit-runtime", {"context": True}]}}]):
            with self.subTest(rules=rules):
                self.assertFalse(audit.evaluate(None, [], rules)["verified"])

    def test_listed_active_ruleset_metadata_never_substitutes_effective_rules(self):
        listed = [{"enforcement": "active", "name": "master", "rules":
                   self.effective(sorted(audit.REQUIRED))}]
        self.assertFalse(audit.evaluate(None, listed, [])["verified"])

    def test_404_classic_continues_to_authenticated_effective_master_endpoint(self):
        endpoints = []
        def request(repo, endpoint, token):
            endpoints.append(endpoint)
            if endpoint == "/branches/master/protection":
                raise urllib.error.HTTPError("https://private", 404, "private", {}, None)
            if endpoint == "/rulesets":
                return [{"id": 26230392, "enforcement": "active"}]
            self.assertEqual(endpoint, "/rules/branches/master")
            return self.effective(sorted(audit.REQUIRED))
        output = io.StringIO()
        with patch.object(audit, "request_json", side_effect=request), \
                patch.dict(audit.os.environ, {"GITHUB_TOKEN": "SECRET"}), \
                patch("sys.argv", ["audit-master-required-checks.py"]), \
                patch("sys.stdout", output):
            audit.main()
        self.assertEqual(endpoints, ["/branches/master/protection", "/rulesets", "/rules/branches/master"])
        self.assertNotIn("SECRET", output.getvalue())
        self.assertNotIn("https:", output.getvalue())

    def test_effective_endpoint_errors_remain_unknown_and_sanitized(self):
        for error in (urllib.error.HTTPError("https://private?key=SECRET", 403, "SECRET", {}, None),
                      urllib.error.HTTPError("https://private", 500, "SECRET", {}, None),
                      urllib.error.URLError("SECRET"), ValueError("SECRET")):
            with self.subTest(error=type(error).__name__):
                def request(repo, endpoint, token):
                    if endpoint == "/branches/master/protection":
                        raise urllib.error.HTTPError("https://private", 404, "private", {}, None)
                    if endpoint == "/rulesets":
                        return []
                    raise error
                with patch.object(audit, "request_json", side_effect=request), \
                        patch.dict(audit.os.environ, {"GITHUB_TOKEN": "SECRET"}), \
                        patch("sys.argv", ["audit-master-required-checks.py"]):
                    with self.assertRaises(SystemExit) as caught:
                        audit.main()
                self.assertIn("effective_branch_rules", str(caught.exception))
                self.assertNotIn("SECRET", str(caught.exception))

    def test_http_error_reports_only_endpoint_and_status(self):
        for failed_endpoint, label in (
            ("/branches/master/protection", "branch_protection"),
            ("/rulesets", "repository_rulesets"),
        ):
            with self.subTest(endpoint=failed_endpoint):
                def fake_request(repo, endpoint, token):
                    if endpoint == failed_endpoint:
                        raise urllib.error.HTTPError(
                            "https://api.github.com/private?token=SECRET",
                            403, "SECRET", {}, io.BytesIO(b"SECRET"))
                    return {"required_status_checks": {"contexts": []}}
                with patch.object(audit, "request_json", side_effect=fake_request):
                    with patch.dict(audit.os.environ, {"GITHUB_TOKEN": "SECRET"}):
                        with patch("sys.argv", ["audit-master-required-checks.py"]):
                            with self.assertRaises(SystemExit) as caught:
                                audit.main()
                message = str(caught.exception)
                self.assertEqual(message, f"UNKNOWN: {label} API returned HTTP 403")
                self.assertNotIn("SECRET", message)
                self.assertNotIn("https:", message)

    def test_non_object_required_checks_are_unverified_not_crash(self):
        for invalid in ([], ["unit-runtime"], "unit-runtime", 42):
            with self.subTest(invalid=invalid):
                result = audit.evaluate({"required_status_checks": invalid}, [])
                self.assertFalse(result["verified"])
                self.assertEqual(result["missing_classic_contexts"], sorted(audit.REQUIRED))
                self.assertIsNone(result["classic_strict_setting"])

    def test_missing_protection_never_passes(self):
        self.assertFalse(audit.evaluate({}, [])["verified"])

    def test_partial_contexts_do_not_pass(self):
        p = {"required_status_checks": {"strict": True, "contexts": ["unit-runtime"]}}
        self.assertFalse(audit.evaluate(p, [])["verified"])

    def test_full_strict_contexts_pass(self):
        p = {"required_status_checks": {"strict": True, "contexts": sorted(audit.REQUIRED)}}
        self.assertTrue(audit.evaluate(p, [])["verified"])

    def test_split_legacy_and_app_bound_checks_are_combined(self):
        required = sorted(audit.REQUIRED)
        p = {"required_status_checks": {
            "strict": True,
            "contexts": required[:2],
            "checks": [{"context": name, "app_id": 123} for name in required[2:]],
        }}
        self.assertTrue(audit.evaluate(p, [])["verified"])

    def test_missing_check_across_both_lists_is_not_verified(self):
        required = sorted(audit.REQUIRED)
        p = {"required_status_checks": {
            "strict": True,
            "contexts": required[:1],
            "checks": [{"context": name, "app_id": 123} for name in required[1:-1]],
        }}
        self.assertFalse(audit.evaluate(p, [])["verified"])

    def test_inactive_or_unscoped_rulesets_do_not_prove_master(self):
        rules = [{"name": "master protection", "enforcement": "active"}]
        self.assertFalse(audit.evaluate({}, rules)["verified"])
        self.assertTrue(audit.evaluate({}, rules)["rulesets_require_manual_scope_review"])

    def test_non_strict_check_configuration_matches_current_policy(self):
        p = {"required_status_checks": {"strict": False, "contexts": sorted(audit.REQUIRED)}}
        self.assertTrue(audit.evaluate(p, [])["verified"])
        self.assertIs(audit.evaluate(p, [])["classic_strict_setting"], False)

    def test_malformed_api_lists_are_not_mistaken_for_required_contexts(self):
        p = {"required_status_checks": {
            "contexts": "unit-runtime",
            "checks": {"context": "security-guards"},
        }}
        result = audit.evaluate(p, [None, {"enforcement": "active"}])
        self.assertFalse(result["verified"])
        self.assertEqual(result["observed_classic_contexts"], [])
        self.assertEqual(result["missing_classic_contexts"], sorted(audit.REQUIRED))
        self.assertTrue(result["rulesets_require_manual_scope_review"])

    def test_missing_classic_contexts_are_reported(self):
        p = {"required_status_checks": {"contexts": ["unit-runtime"], "checks": []}}
        result = audit.evaluate(p, [])
        self.assertFalse(result["verified"])
        self.assertEqual(result["missing_classic_contexts"],
                         sorted(audit.REQUIRED - {"unit-runtime"}))

    def test_required_fast_emits_read_only_protection_observation(self):
        root = Path(__file__).resolve().parents[3]
        workflow = (root / ".github/workflows/jornada-pr-required-fast.yml").read_text(
            encoding="utf-8")
        self.assertIn("Observe master required-check protection (read-only, nonblocking)", workflow)
        self.assertIn("python3 Solution/scripts/audit-master-required-checks.py", workflow)
        self.assertIn("continue-on-error: true", workflow)
        self.assertIn("actions: read", workflow)
        self.assertIn("GITHUB_STEP_SUMMARY", workflow)
        self.assertNotIn("actions: write", workflow)

    def test_classify_impact_is_indirect_not_fourth_direct_check(self):
        self.assertNotIn("classify-impact", audit.REQUIRED)


if __name__ == "__main__":
    unittest.main()
