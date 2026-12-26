#!/usr/bin/env python3
"""Fail closed if the CI refactor silently removes mandatory validation jobs."""
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = ROOT / ".github/workflows/ci.yml"
REQUIRED = (
    "impact", "dependency-lock", "ddl-upgrade", "unit",
    "security-analysis", "harness-smoke", "e2e",
    "deterministic-build", "integration-sql", "dt10-evidence",
)


def test_required_ci_jobs_present():
    workflow = WORKFLOW.read_text(encoding="utf-8")
    assert re.search(r"(?m)^jobs:\s*$", workflow)
    names = set(re.findall(r"(?m)^  ([a-z][a-z0-9-]*):\s*$", workflow))
    missing = set(REQUIRED) - names
    assert not missing, f"Required CI jobs removed: {sorted(missing)}"


def test_full_gate_is_fail_closed():
    workflow = WORKFLOW.read_text(encoding="utf-8")
    for name in REQUIRED[1:]:
        block = re.search(
            rf"(?ms)^  {re.escape(name)}:\s*\n(.*?)(?=^  [a-z][a-z0-9-]*:\s*$|\Z)",
            workflow,
        )
        assert block, f"Missing CI job: {name}"
        assert "needs:" in block.group(1), f"CI job {name} must declare dependencies"

def test_unit_parallel_contracts_and_runtime_are_both_mandatory():
    """Both exhaustive static guards and compiled unit/coverage must be green."""
    workflow = WORKFLOW.read_text(encoding="utf-8")
    def job(name):
        match = re.search(
            rf"(?ms)^  {re.escape(name)}:\s*\n(.*?)(?=^  [a-z][a-z0-9-]*:\s*$|\Z)",
            workflow,
        )
        assert match, "Missing CI unit job: " + name
        return match.group(1)
    contracts = job("unit-contracts")
    runtime = job("unit-runtime")
    aggregate = job("unit")
    for part in (contracts, runtime):
        assert "needs: [impact, dependency-lock]" in part
        assert "needs.dependency-lock.result == 'success'" in part
        assert "dotnet restore Jornada.sln --locked-mode" in part
        assert "name: nuget-lockfiles" in part
        assert "dotnet-version: '10.0.113'" in part
        assert "persist-credentials: false" in part
    for protected in (
        "Gate source sanity and pinned workflow actions",
        "Gate destructive DDL changes",
        "Gate authorization matrix and negative mutations",
        "Gate security/data-minimization surface",
        "Gate HML contracts without fabricating approvals",
        "Gate architecture",
    ):
        if protected == "Gate architecture":
            protected = "Gate project dependency architecture"
        assert protected in contracts, "Contract removed: " + protected
    for protected in (
        "dotnet build Jornada.sln --configuration Release --no-restore",
        "Unit tests must execute without skips",
        "OpenAPI runtime conformance must execute for all 19 operations",
        "T0.1e Console actual Chromium browser click acceptance",
        "Upload CycloneDX SBOM",
        "Audit transitive NuGet vulnerabilities",
    ):
        assert protected in runtime, "Runtime gate removed: " + protected
    cpf_late = (ROOT / ".github/workflows/dt05-cpf-late-e2e.yml").read_text(encoding="utf-8")
    assert "run: ./scripts/local-e2e.ps1 -VerifyLinkageRunner -Dt05CpfLate -AllowSyntheticReset" in cpf_late
    assert "Upload three-wave evidence, SQL assertions and logs" in cpf_late
    assert "dotnet build Jornada.sln" not in contracts
    assert "Unit tests must execute without skips" not in contracts
    assert "needs: [impact, unit-contracts, unit-runtime]" in aggregate
    assert "if: always() && needs.impact.outputs.run_full == 'true'" in aggregate
    assert '"$CONTRACT_RESULT" == success' in aggregate
    assert '"$RUNTIME_RESULT" == success' in aggregate
    for name in ("unit-test-evidence", "openapi-runtime-evidence", "sbom-cyclonedx"):
        assert "name: " + name in aggregate
        assert "name: " + name in runtime
    for proof in ("unit-evidence/unit.trx", "coverage.cobertura.xml",
                  "openapi-evidence/openapi-runtime.trx", "sbom-evidence/sbom.cdx.json"):
        assert proof in aggregate, "Missing same-run evidence proof: " + proof



def test_security_guards_codeql_and_aggregate_are_independent_and_mandatory():
    workflow = WORKFLOW.read_text(encoding="utf-8")

    def job(name):
        match = re.search(
            rf"(?ms)^  {re.escape(name)}:\s*\n(.*?)(?=^  [a-z][a-z0-9-]*:\s*$|\Z)",
            workflow,
        )
        assert match, "Missing security job: " + name
        return match.group(1)

    guards = job("security-guards")
    codeql = job("security-codeql")
    aggregate = job("security-analysis")

    for part in (guards, codeql):
        assert "needs: [impact, dependency-lock]" in part
        assert "needs.dependency-lock.result == 'success'" in part
        assert "dotnet restore Jornada.sln --locked-mode" in part
        assert "dotnet restore tests/Jornada.Integration.Tests/Jornada.Integration.Tests.csproj --locked-mode" in part
        assert "dotnet-version: '10.0.113'" in part
        assert "name: nuget-lockfiles" in part
        assert "persist-credentials: false" in part
        assert "if-no-files-found: error" in part

    for item in (
        "Test Bash SQL entrypoints keep local passwords out of argv",
        "Gate source sanity and workflow action pins",
        "Test secure local SQL credential bootstrap",
        "Verify SQL credentials never enter CI Docker argv",
        "Verify RC SQL commands use temporary environment credentials",
        "Test Gitleaks scanner failure paths",
        "GITLEAKS_LINUX_X64_SHA256",
        "Scan current tree with Gitleaks",
        "Audit NuGet vulnerabilities as structured evidence",
        "vulnerability-evidence-gate.py",
        "name: security-guards-evidence",
    ):
        assert item in guards, "Static security coverage dropped: " + item

    for item in (
        "security-events: write",
        "github/codeql-action/init@2892aa5e19bbd11bc0cff5427e3b750a04d9e3c2",
        "github/codeql-action/analyze@2892aa5e19bbd11bc0cff5427e3b750a04d9e3c2",
        "queries: security-extended",
        "build-mode: manual",
        "dotnet build Jornada.sln --configuration Release --no-restore",
        "upload: never",
        "sarif-security-gate.py",
        "name: security-codeql-evidence",
    ):
        assert item in codeql, "CodeQL protection dropped: " + item
    assert "security-events: write" not in guards
    assert "security-events: write" not in aggregate
    assert "github/codeql-action" not in guards
    assert "needs: [impact, security-guards, security-codeql]" in aggregate
    assert "if: always() && needs.impact.outputs.run_full == 'true'" in aggregate
    assert '"$GUARD_RESULT" == success' in aggregate
    assert '"$CODEQL_RESULT" == success' in aggregate
    for name in (
        "security-guards-evidence", "security-codeql-evidence",
        "security-analysis-evidence",
    ):
        assert "name: " + name in aggregate
    for name in (
        "gitleaks-current-tree.json", "vulnerability-summary.json",
        "sarif-summary.json", "*.sarif",
    ):
        assert name in aggregate, "Missing same-run security evidence: " + name



def test_dt10_reusable_job_has_same_gate_and_real_sql_acceptance():
    """DT10 moves to a reusable job without erasing the mandatory CI contract."""
    caller = WORKFLOW.read_text(encoding="utf-8")
    reusable = ROOT / ".github/workflows/dt10-evidence.yml"
    assert reusable.is_file(), "DT10 reusable workflow removed"
    evidence = reusable.read_text(encoding="utf-8")
    block = re.search(
        r"(?ms)^  dt10-evidence:\s*\n(.*?)(?=^  [a-z][a-z0-9-]*:\s*$|\Z)",
        caller,
    )
    assert block, "DT10 caller status check missing"
    body = block.group(1)
    assert "needs: [impact, dependency-lock]" in body, "DT10 lost verified NuGet dependency"
    assert "github.event_name == 'push'" in body
    assert "needs.impact.outputs.run_dt10 == 'true'" in body
    assert "needs.dependency-lock.result == 'success'" in body
    assert "uses: ./.github/workflows/dt10-evidence.yml" in body
    assert "workflow_call:" in evidence, "DT10 is not callable"
    assert evidence.count("  dt10-evidence:") == 1
    assert "jobs:\n  dt10-evidence:" in evidence
    assert "runs-on: ubuntu-latest" in evidence
    assert "timeout-minutes: 60" in evidence
    assert "permissions:\n  contents: read" in evidence
    startup = (ROOT / "Solution/scripts/local-ci-start-sql.sh").read_text()
    assert 'local-ci-start-sql.sh" dt10-evidence' in evidence
    assert "mcr.microsoft.com/mssql/server:2022-CU26-ubuntu-22.04@sha256:" in startup
    assert "name: nuget-lockfiles" in evidence
    assert "dotnet restore Jornada.sln --locked-mode" in evidence
    assert "dotnet build Jornada.sln --configuration Release --no-restore" in evidence
    assert "dt10-evidence) database=JornadaSyntheticDev;" in startup
    assert "TestCategory=DT10Evidence" in evidence
    assert "--forbid-skipped --minimum-tests 4" in evidence
    assert "name: Upload DT-10 evidence" in evidence
    assert "if: always()" in evidence
    assert "if-no-files-found: error" in evidence
    assert "name: dt10-evidence" in evidence
    assert "Solution/.local/test-evidence/dt10" in evidence
    policy = json.loads(
        (ROOT / "Solution/config/security/source-sanity-policy.json").read_text(encoding="utf-8")
    )
    for key in ("allowedInsecureSqlGlobs", "allowedPasswordLiteralGlobs"):
        assert ".github/workflows/dt10-evidence.yml" in policy[key], (
            "synthetic CI-only credentials must stay explicitly audited by exact filename"
        )
    classifier = (ROOT / "Solution/scripts/ci-impact-classifier.py").read_text(encoding="utf-8")
    assert '".github/workflows/dt10-evidence.yml"' in classifier, (
        "changes to reusable DT10 must trigger its SQL evidence gate"
    )



def test_parallel_e2e_keeps_both_real_suites_and_aggregated_gate():
    workflow = WORKFLOW.read_text(encoding="utf-8")
    def block(name):
        found = re.search(
            rf"(?ms)^  {re.escape(name)}:\s*\n(.*?)(?=^  [a-z][a-z0-9-]*:\s*$|\Z)",
            workflow,
        )
        assert found, f"Missing E2E job {name}"
        return found.group(1)

    console = block("e2e-console")
    private = block("e2e-private-sql")
    gate = block("e2e")
    for item in (console, private):
        assert "needs: [impact, dependency-lock]" in item
        assert "needs.impact.outputs.run_full == 'true'" in item
        assert "needs.dependency-lock.result == 'success'" in item
        assert "name: nuget-lockfiles" in item
    # Browser job is pinned to a Playwright-compatible image. The SQL-only
    # branch remains independent on the latest runner.
    assert "runs-on: ubuntu-24.04" in console
    assert "runs-on: ubuntu-latest" in private
    assert "jornada-runner.py --profile e2e --allow-reset e2e" in console
    assert "JORNADA_E2E_LOCKED_RESTORE: 'true'" in console
    assert "name: local-e2e-evidence" in console
    assert "scripts/e2e-private-sql-bootstrap-runtime.sh" in private
    assert "JORNADA_WORKERS_E2E_RUNTIME_TEST: 'true'" in private
    assert "dotnet restore Jornada.sln --locked-mode" in private
    assert "dotnet build src/Jornada.DevConsole/Jornada.DevConsole.csproj --configuration Release --no-restore" in private
    assert "name: e2e-private-sql-evidence" in private
    assert "if-no-files-found: error" in private
    assert "needs: [impact, e2e-console, e2e-private-sql]" in gate
    assert "always() && needs.impact.outputs.run_full == 'true'" in gate
    assert 'test "$ZIP_RESULT" = success' in gate
    assert 'test "$PRIVATE_RESULT" = success' in gate
    assert "name: local-e2e-evidence" in gate
    assert "name: e2e-private-sql-evidence" in gate
    assert "c3-2d-sql-bootstrap/summary.json" in gate
    assert "permissions:\n      actions: read\n      contents: read" in gate



import unittest

class CiGateContractTests(unittest.TestCase):
    def test_required_jobs(self):
        test_required_ci_jobs_present()

    def test_dependencies(self):
        test_full_gate_is_fail_closed()

    def test_parallel_e2e(self):
        test_parallel_e2e_keeps_both_real_suites_and_aggregated_gate()

    def test_security_parallel(self):
        test_security_guards_codeql_and_aggregate_are_independent_and_mandatory()

    def test_unit_parallel(self):
        test_unit_parallel_contracts_and_runtime_are_both_mandatory()

    def test_dt10_reusable(self):
        test_dt10_reusable_job_has_same_gate_and_real_sql_acceptance()



class TestMasterPushPhysicalWorkflowPolicy(__import__("unittest").TestCase):
    """Run by fast PR gate as fail-closed physical-workflow preflight."""

    def test_full_master_ci_and_required_fast_pr_checks(self):
        full = WORKFLOW.read_text(encoding="utf-8")
        fast = (ROOT / ".github/workflows/jornada-pr-required-fast.yml").read_text(encoding="utf-8")
        self.assertIn("  push:", full)
        self.assertIn("  workflow_dispatch:", full)
        self.assertNotIn("  pull_request:", full)
        self.assertIn("  pull_request:", fast)
        for name in ("unit-runtime", "deterministic-build", "security-guards"):
            self.assertIn("  " + name + ":", fast)

    def test_physical_workflows_have_sha_and_branch_on_push(self):
        files = (
            "v9-v3-direct-physical.yml", "v9-v3-broad-train-regression.yml",
            "v9-mu-seed42-technical-regression.yml", "v9-mu-tf0-controlled-same-frame.yml",
            "v9-v3-surname-dependence-plan.yml",
        )
        for filename in files:
            with self.subTest(filename=filename):
                data = (ROOT / ".github/workflows" / filename).read_text(encoding="utf-8")
                self.assertIn("  push:", data)
                self.assertIn("github.sha", data)
                self.assertNotIn("github.event.pull_request.head.sha", data)
                self.assertNotIn("github.event.pull_request.head.repo", data)
                self.assertNotIn("github.head_ref", data)
                self.assertIn("github.ref", data)

    def test_chromium_browser_jobs_use_supported_ubuntu_2404(self):
        """Playwright 1.56 must not silently move to unsupported ubuntu26.04."""
        workflow = WORKFLOW.read_text(encoding="utf-8")
        for job in ("unit-runtime", "e2e-console"):
            with self.subTest(job=job):
                match = re.search(
                    rf"(?ms)^  {job}:\s*\n(.*?)(?=^  [a-z][a-z0-9-]*:\s*$|\Z)",
                    workflow)
                self.assertIsNotNone(match)
                self.assertIn("runs-on: ubuntu-24.04", match.group(1))
                self.assertIn("playwright install --with-deps chromium", match.group(1))
                self.assertNotIn("runs-on: ubuntu-latest", match.group(1))

    def test_windows_and_independent_verification_run_only_on_master(self):
        """Never create Windows bundles or execute the independent SQL suite on PRs."""
        for filename, job in (
            ("windows-production-installer.yml", "windows-production-bundle"),
            ("linkage-independent-validation.yml", "independent-validation"),
        ):
            with self.subTest(workflow=filename):
                data = (ROOT / ".github/workflows" / filename).read_text(encoding="utf-8")
                trigger = data.split("\njobs:\n", 1)[0]
                self.assertIn("\n  push:\n    branches:\n      - master\n", trigger)
                self.assertIn("\n  workflow_dispatch:\n", trigger)
                self.assertNotIn("\n  pull_request:", trigger,
                    "Feature PRs must not execute these expensive full-master proofs")
                self.assertIn(f"  {job}:\n    if: github.ref == 'refs/heads/master'", data)
                self.assertIn("    paths:\n", trigger,
                    "Keep existing master-push path filters; do not fan out every commit")
        fast = (ROOT / ".github/workflows/jornada-pr-required-fast.yml").read_text(encoding="utf-8")
        self.assertIn("\n  pull_request:\n", fast)
        for gate in ("unit-runtime", "deterministic-build", "security-guards"):
            self.assertIn(f"  {gate}:", fast)

    def test_30k_push_diff_and_job_cannot_be_skipped_silently(self):
        data = (ROOT / ".github/workflows/v9-physical-seed42-probe.yml").read_text(encoding="utf-8")
        # Never trust only the immediately previous push: earlier failed
        # physical changes remain uncovered until a real SQL 30k succeeds.
        self.assertNotIn("github.event.before", data)
        self.assertIn("v9-physical-coverage-baseline.py", data)
        self.assertIn("--no-validated-baseline", data)
        self.assertIn("git merge-base --is-ancestor", data)
        self.assertIn("BASE_SHA=", data)
        self.assertIn("CHECKOUT_SHA: ${{ github.sha }}", data)
        self.assertIn("&& github.event_name == 'push'", data)
        self.assertIn("--mode auto_30k", data)
        self.assertIn('"$PHYSICAL_RESULT" == "success"', data)
        self.assertIn("v9-tf-ref-provenance-gate.py", data)
        self.assertIn("NOT_REQUIRED_FOR_THIS_DIFF", data)
        self.assertNotIn("TF_SHA: ${{ github.event.pull_request.head.sha", data)
        fast = (ROOT / ".github/workflows/jornada-pr-required-fast.yml").read_text(encoding="utf-8")
        for tag in ("actions/checkout@v4", "actions/setup-python@v5", "actions/setup-dotnet@v4"):
            self.assertNotIn(tag, fast)


class IntegralDevWorkflowTests(unittest.TestCase):
    @staticmethod
    def parse_workflow(filename):
        # Ubuntu provides PyYAML for system Python, independently of setup-python.
        import subprocess
        workflow = ROOT / ".github/workflows" / filename
        parse = "import json,sys,yaml; print(json.dumps(yaml.load(sys.stdin, Loader=yaml.BaseLoader)))"
        return json.loads(subprocess.check_output(
            ["/usr/bin/python3", "-c", parse], input=workflow.read_text(), text=True))

    @classmethod
    def setUpClass(cls):
        cls.workflow = cls.parse_workflow("jornada-e2e-integral-v9-dev.yml")
        cls.steps = cls.workflow["jobs"]["dev-1k"]["steps"]

    def test_only_manual_dispatch_on_a_read_only_hosted_runner(self):
        self.assertEqual(list(self.workflow["on"]), ["workflow_dispatch"])
        inputs = self.workflow["on"]["workflow_dispatch"]["inputs"]
        self.assertEqual(set(inputs), {"expected_sha", "http_cohort_10k", "incremental_1k", "paired_2011", "paired_processor", "causal_order", "p3_causal", "incremental_rank_diagnostic", "incremental_10k_orders", "incremental_order_a_diagnostic", "stock2097", "stock2099", "accepted2099", "mitigation_c1931", "decision_profile", "g4_1931", "g4c_1931", "dev_profile"})
        self.assertEqual([inputs["dev_profile"][k] for k in ("type","default","options")], ["choice","9.2.0",["9.2.0","9.1.0"]])
        self.assertEqual([inputs["decision_profile"][k] for k in ("type","default","options")], ["choice","none",["none","control","decades"]])
        self.assertEqual((inputs["mitigation_c1931"]["type"], inputs["mitigation_c1931"]["default"]), ("boolean", "false"))
        self.assertEqual((inputs["g4c_1931"]["type"], inputs["g4c_1931"]["default"]), ("boolean", "false"))
        self.assertEqual((inputs["g4_1931"]["type"], inputs["g4_1931"]["default"]), ("boolean", "false"))
        self.assertEqual((inputs["stock2097"]["type"], inputs["stock2097"]["default"]), ("boolean", "false"))
        self.assertEqual((inputs["stock2099"]["type"], inputs["stock2099"]["default"]), ("boolean", "false"))
        self.assertEqual((inputs["incremental_rank_diagnostic"]["type"], inputs["incremental_rank_diagnostic"]["default"]), ("boolean", "false"))
        self.assertEqual((inputs["incremental_1k"]["type"], inputs["incremental_1k"]["default"]), ("boolean", "false"))
        self.assertEqual(inputs["expected_sha"]["required"], "true")
        self.assertEqual(self.workflow["permissions"], {"contents": "read"})
        job = self.workflow["jobs"]["dev-1k"]
        self.assertEqual(job["runs-on"], "ubuntu-latest")
        self.assertEqual(job["timeout-minutes"], "${{ (inputs.causal_order == 'accepted-40k' || inputs.stock2099 && inputs.causal_order == 'lower38-20k') && 330 || inputs.causal_order == 'lower38-20k' && 234 || inputs.causal_order == 'lower38-parity' && 75 || inputs.causal_order == 'lower38-proof' && 53 || inputs.causal_order == 'lower38-train' && 122 || inputs.causal_order == 'lower38-small' && 50 || inputs.causal_order == 'p5-grupos-ensaio' && 65 || inputs.causal_order == 'p5-grupos-20k' && 150 || inputs.causal_order == 'p5-b-contraste' && 110 || (inputs.p3_causal || inputs.incremental_10k_orders || inputs.causal_order == 'p5-b-40k') && 330 || 120 }}")
        self.assertEqual((inputs["incremental_10k_orders"]["type"], inputs["incremental_10k_orders"]["default"]), ("boolean", "false"))
        self.assertEqual(self.steps[0]["id"], "admission")
        self.assertEqual(self.steps[1]["with"]["ref"], "${{ github.sha }}")
        self.assertEqual(self.steps[1]["with"]["persist-credentials"], "false")

    def test_custody_permission_is_job_scoped_and_bound_to_pinned_verifier(self):
        jobs = self.workflow["jobs"]
        self.assertEqual(jobs["dev-1k"].get("permissions"), {"contents": "read", "actions": "read"})
        for name, job in jobs.items():
            if name != "dev-1k":
                self.assertNotIn("actions", job.get("permissions", {}))
        ids = [step.get("id") for step in self.steps]
        self.assertLess(ids.index("checkout"), ids.index("custody"))
        self.assertLess(ids.index("custody"), ids.index("http"))
        step = self.steps[ids.index("custody")]
        self.assertEqual(step["env"]["GH_TOKEN"], "${{ github.token }}")
        self.assertIn("python3 Solution/scripts/v9-winner38-custody.py runner", step["run"])
        self.assertNotIn("continue-on-error", step)

    def test_integral_dispatch_uses_operational_rounds_after_custody(self):
        ids = [step.get("id") for step in self.steps]
        self.assertLess(ids.index("custody"), ids.index("incremental_second_round"))
        self.assertLess(ids.index("cleanup"), ids.index("incremental_second_round"))
        self.assertLess(ids.index("incremental_second_round"), ids.index("repeat_comparison"))
        action = (ROOT / ".github/actions/v9-dev-full-1k/action.yml").read_text()
        for retired in ("run_cli full", "run_cli repeat", "e2e-http-cohort-run.sh"):
            self.assertNotIn(retired, action)
        for command in ("--v9-dev-incremental-queue install", "v9-incremental-physical-1k.py", "v9-incremental-repeat.sh"):
            self.assertIn(command, action)

    def test_automatic_gate_runs_the_queue_and_requires_the_recovery_receipt(self):
        standalone = self.parse_workflow("jornada-v9-dev-1k-physical.yml")
        steps = standalone["jobs"]["dev-1k-physical"]["steps"]
        physical, recovery = [s for s in steps if s.get("uses") == "./.github/actions/v9-dev-full-1k"]
        self.assertEqual(physical["with"], {"physical_incremental": "true"})
        self.assertEqual(physical["env"]["Linkage__V9DevDeliveryQueue"], "true")
        self.assertEqual(recovery["with"], {"directed_preflight": "true"})
        self.assertNotIn("if", recovery)
        self.assertFalse(any(s.get("continue-on-error") for s in steps))
        action = (ROOT / ".github/actions/v9-dev-full-1k/action.yml").read_text()
        self.assertIn('[[ -s "$root/catalog.sql" && -s "$RUNNER_TEMP/v9-e2e-1k-aggregate/physical-incremental.json" ]]', action)
        self.assertIn('python3 scripts/v9-incremental-physical-1k.py', action)

    def test_dispatch_guard_rejects_wrong_ref_sha_event_owner_or_protection(self):
        import subprocess
        sha = "a" * 40
        env = {"GITHUB_REPOSITORY": "lucianox777/Jornada", "GITHUB_EVENT_NAME": "workflow_dispatch",
               "GITHUB_REF": "refs/heads/master", "GITHUB_REF_TYPE": "branch", "GITHUB_REF_PROTECTED": "true",
               "GITHUB_ACTOR": "lucianox777", "GITHUB_TRIGGERING_ACTOR": "lucianox777",
               "GITHUB_REPOSITORY_OWNER": "lucianox777", "GITHUB_SHA": sha, "EXPECTED_SHA": sha, "INCREMENTAL": "false", "HTTP_10K": "false"}
        script = self.steps[0]["run"]
        self.assertEqual(subprocess.run(["bash", "-c", script], env=env).returncode, 0)
        self.assertNotEqual(subprocess.run(["bash","-c",script], env={**env,"INCREMENTAL":"true","ORDERS":"true"}).returncode, 0)
        for key, value in [("GITHUB_REF", "refs/heads/feature"), ("GITHUB_REF_TYPE", "tag"),
                           ("GITHUB_EVENT_NAME", "push"), ("GITHUB_REF_PROTECTED", "false"),
                           ("EXPECTED_SHA", "b" * 40), ("EXPECTED_SHA", "abc"),
                           ("GITHUB_REPOSITORY", "fork/Jornada"), ("GITHUB_ACTOR", "other"),
                           ("GITHUB_TRIGGERING_ACTOR", "other")]:
            with self.subTest(key=key, value=value):
                self.assertNotEqual(subprocess.run(["bash", "-c", script], env={**env, key: value}).returncode, 0)

    def test_scale40k_guard_requires_protected_opt_in_without_other_modes(self):
        import subprocess
        import tempfile

        with tempfile.TemporaryDirectory() as temp:
            env = dict(GITHUB_REPOSITORY="lucianox777/Jornada", GITHUB_REPOSITORY_OWNER="lucianox777",
                       GITHUB_ACTOR="lucianox777", GITHUB_TRIGGERING_ACTOR="lucianox777",
                       GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_REF="refs/heads/master", GITHUB_REF_TYPE="branch",
                       GITHUB_REF_PROTECTED="true", EXPECTED_SHA="a"*40, GITHUB_SHA="a"*40,
                       JORNADA_P3_TARGET_ORDER="accepted-40k", JORNADA_E2E_ACCEPTED_2099="true",
                       JORNADA_P3_CAUSAL="false", JORNADA_ORDER_A_DIAGNOSTIC="false", JORNADA_RANK_DIAGNOSTIC="false",
                       JORNADA_PAIRED_2011="false", JORNADA_PAIRED_PROCESSOR="false", ORIGINAL_PAIR="false",
                       JORNADA_STOCK2097="false", JORNADA_STOCK2099="false",
                       HTTP_10K="false", ORDERS="false", INCREMENTAL="false", GITHUB_ENV=temp+"/env")
            script = self.steps[0]["run"]
            self.assertEqual(subprocess.run(["bash","-c",script], env=env).returncode, 0)
            variant = env | {"JORNADA_MITIGATION_C": "true"}
            self.assertEqual(subprocess.run(["bash","-c",script], env=variant).returncode, 0)
            for key, value in (("JORNADA_P3_TARGET_ORDER", "none"), ("JORNADA_MITIGATION_C", "unknown"),
                               ("JORNADA_E2E_ACCEPTED_2099", "false"), ("GITHUB_REF_PROTECTED", "false")):
                self.assertNotEqual(subprocess.run(["bash","-c",script], env=variant|{key:value}).returncode, 0)
            for key, value in (("JORNADA_E2E_ACCEPTED_2099","false"), ("ORDERS","true"), ("INCREMENTAL","true"),
                               ("JORNADA_STOCK2099","true"), ("GITHUB_REF_PROTECTED","false")):
                self.assertNotEqual(subprocess.run(["bash","-c",script], env=env|{key:value}).returncode, 0)

    def test_rank_diagnostic_requires_incremental_1k_and_excludes_10k(self):
        import os
        import subprocess
        script = self.steps[0]["run"]
        env = dict(os.environ, GITHUB_REPOSITORY="lucianox777/Jornada", GITHUB_REPOSITORY_OWNER="lucianox777",
                   GITHUB_ACTOR="lucianox777", GITHUB_TRIGGERING_ACTOR="lucianox777",
                   GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_REF="refs/heads/master", GITHUB_REF_TYPE="branch",
                   GITHUB_REF_PROTECTED="true", EXPECTED_SHA="a"*40, GITHUB_SHA="a"*40, JORNADA_RANK_DIAGNOSTIC="true")
        for incremental, ten_k, allowed in [("true", "false", True), ("false", "false", False), ("true", "true", False)]:
            result = subprocess.run(["bash", "-c", script], env=dict(env, INCREMENTAL=incremental, HTTP_10K=ten_k))
            self.assertEqual(result.returncode == 0, allowed)

    def test_checkout_guard_rejects_a_master_that_moved(self):
        import os
        import subprocess
        import tempfile
        guard = self.steps[2]["run"]
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp, "repo")
            subprocess.run(["git", "init", "-q", "-b", "master", str(repo)], check=True)
            def git(*args):
                return subprocess.check_output(["git", "-c", "user.name=Test", "-c", "user.email=test@localhost",
                                                *args], cwd=repo, text=True).strip()
            git("commit", "-q", "--allow-empty", "-m", "initial")
            sha = git("rev-parse", "HEAD")
            job = Path(temp, "job")
            subprocess.run(["git", "clone", "-q", str(repo), str(job)], check=True)
            def verify(value):
                return subprocess.run(["bash", "-c", guard], cwd=job, env={**os.environ, "GITHUB_SHA": value}).returncode
            self.assertEqual(verify(sha), 0)
            self.assertNotEqual(verify("f" * 40), 0)
            git("commit", "-q", "--allow-empty", "-m", "advanced")
            self.assertNotEqual(verify(sha), 0)

    def test_order_dispatch_is_exclusive_and_uses_three_clean_databases(self):
        env = dict(GITHUB_REPOSITORY="lucianox777/Jornada", GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_REF="refs/heads/master",
                   GITHUB_REF_TYPE="branch", GITHUB_REF_PROTECTED="true", GITHUB_ACTOR="lucianox777",
                   GITHUB_TRIGGERING_ACTOR="lucianox777", GITHUB_REPOSITORY_OWNER="lucianox777", GITHUB_SHA="a"*40,
                   EXPECTED_SHA="a"*40, INCREMENTAL="false", HTTP_10K="false", JORNADA_RANK_DIAGNOSTIC="false", ORDERS="true")
        import subprocess
        def admitted(**overrides):
            return subprocess.run(["bash", "-c", self.steps[0]["run"]], env={**env, **overrides}).returncode == 0
        self.assertTrue(admitted())
        self.assertTrue(admitted(JORNADA_P3_TARGET_ORDER="vinculo-vigente"))
        self.assertFalse(admitted(JORNADA_P3_TARGET_ORDER="vinculo-vigente", ORDERS="false"))
        self.assertFalse(admitted(JORNADA_P3_TARGET_ORDER="vinculo-vigente", JORNADA_P3_CAUSAL="true"))
        self.assertFalse(admitted(JORNADA_P3_TARGET_ORDER="vinculo-vigente", JORNADA_ORDER_A_DIAGNOSTIC="true"))
        self.assertTrue(admitted(JORNADA_P3_TARGET_ORDER="cpf-vigente"))
        self.assertTrue(admitted(JORNADA_P3_TARGET_ORDER="cpf-vigente", ORDERS="false", INCREMENTAL="true"))
        self.assertFalse(admitted(JORNADA_P3_TARGET_ORDER="cpf-vigente", ORDERS="false"))
        self.assertFalse(admitted(JORNADA_P3_TARGET_ORDER="cpf-vigente", JORNADA_P3_CAUSAL="true"))
        self.assertFalse(admitted(JORNADA_P3_TARGET_ORDER="cpf-vigente", JORNADA_ORDER_A_DIAGNOSTIC="true"))
        processor = dict(JORNADA_PAIRED_PROCESSOR="true", JORNADA_PAIRED_2011="true", INCREMENTAL="true", ORDERS="false")
        self.assertTrue(admitted(**processor))
        self.assertFalse(admitted(**processor, ORIGINAL_PAIR="true"))
        self.assertFalse(admitted(**processor, JORNADA_RANK_DIAGNOSTIC="true"))
        self.assertFalse(admitted(JORNADA_PAIRED_2011="true"))
        self.assertTrue(admitted(JORNADA_PAIRED_2011="true", INCREMENTAL="true", ORDERS="false"))
        self.assertFalse(admitted(JORNADA_PAIRED_2011="true", INCREMENTAL="true", ORDERS="false", JORNADA_RANK_DIAGNOSTIC="true"))
        self.assertFalse(admitted(JORNADA_P3_CAUSAL="true"))
        for order in ("A", "C", "B"):
            self.assertTrue(admitted(JORNADA_P3_CAUSAL="true", JORNADA_P3_TARGET_ORDER=order))
            self.assertFalse(admitted(JORNADA_P3_TARGET_ORDER=order))
        self.assertFalse(admitted(JORNADA_P3_CAUSAL="true", JORNADA_P3_TARGET_ORDER="ABC"))
        self.assertFalse(admitted(JORNADA_P3_CAUSAL="true", ORDERS="false"))
        self.assertFalse(admitted(JORNADA_P3_CAUSAL="true", JORNADA_ORDER_A_DIAGNOSTIC="true"))
        self.assertTrue(admitted(JORNADA_ORDER_A_DIAGNOSTIC="true"))
        self.assertFalse(admitted(JORNADA_ORDER_A_DIAGNOSTIC="true", ORDERS="false"))
        self.assertEqual(self.workflow["on"]["workflow_dispatch"]["inputs"]["incremental_order_a_diagnostic"]["default"], "false")
        for key in ("INCREMENTAL", "HTTP_10K", "JORNADA_RANK_DIAGNOSTIC"):
            self.assertFalse(admitted(**{key:"true"}))
        targets=[s for s in self.steps if s.get("id") in ("target_p3", "target_p1")]
        self.assertEqual([s["env"]["JORNADA_P3_CAUSAL_VARIANT"] for s in targets], ["P3","P1"])
        for step in targets:
            self.assertEqual(step["timeout-minutes"], "98")
            self.assertEqual(step["with"], {"incremental_order":"${{ inputs.causal_order }}",
                                           "incremental_round":"${{ steps.target_prepare.outputs.round }}"})
        orders=[s for s in self.steps if s.get("id") in ("order_a", "order_b", "order_c")]
        self.assertEqual([(s["with"]["incremental_order"],s["with"]["incremental_round"]) for s in orders], list(zip("ACB","132")))
        for s in orders[1:]:
            self.assertIn("!inputs.incremental_order_a_diagnostic",s["if"])
        for s in orders:
            self.assertIn("steps.custody.outcome == 'success'", s["if"])
            self.assertEqual(s["timeout-minutes"], "98")
            self.assertEqual(s["env"]["JORNADA_E2E_HTTP_VOLUME_COUNT"], "10000")

    def test_target_dispatch_step_plan(self):
        # Evaluate this workflow's boolean conditions against the actual outcomes
        # of preceding steps. Only the operators and contexts used here are accepted.
        import sqlite3
        from contextlib import closing
        token = re.compile(r"inputs\.(\w+)|steps\.(\w+)\.outcome|success\(\)|always\(\)|'success'|'failure'|'skipped'|'p5-b-40k'|'p5-b-contraste'|'p5-grupos-ensaio'|'p5-grupos-20k'|'lower38-small'|'lower38-train'|'lower38-proof'|'lower38-parity'|'lower38-20k'|'accepted-40k'|'control'|'decades'|!=|==|&&|\|\||!|[()]")
        operators = {"&&":"AND", "||":"OR", "!":"NOT", "==":"=", "!=":"<>", "(":"(", ")":")"}
        inputs = self.workflow["on"]["workflow_dispatch"]["inputs"]
        expected = [
            "admission", "actions/checkout", "checkout", "custody", "actions/setup-dotnet",
            "Preparar restore bloqueado", "target_prepare", "target_p3", "Selar a conclusão da candidata e separar os estados",
            "target_p1", "target_compare", "target_receipt", "Descartar a cópia privada da tentativa",
        ]
        orders = ("A", "C", "B", "p5-b-40k", "p5-b-contraste", "p5-grupos-ensaio", "p5-grupos-20k", "lower38-small","lower38-train","lower38-proof","lower38-parity","lower38-20k","accepted-40k")
        for order, profile in ([(x,"none") for x in orders] + [("accepted-40k",p) for p in ("control","decades")]):
            flags = {k: v.get("default") == "true" for k, v in inputs.items() if v["type"] == "boolean"}
            contrast = order == "p5-b-contraste"
            groups = order.startswith("p5-grupos-")
            panel = order in ("lower38-small","lower38-train")
            proof = order == "lower38-proof"
            accepted_scale = order == "accepted-40k"
            scale = order in ("lower38-20k","accepted-40k")
            parity = order == "lower38-parity"
            pilot = order.startswith("p5-") or panel or proof or parity or scale
            stage = "accepted_scale" if accepted_scale else "threshold_contrast" if scale else "threshold_parity" if parity else "lower_proof" if proof else "lower_panel" if panel else "group_study" if groups else "contrast" if contrast else "p5"
            flags.update(decision_profile=profile, incremental_10k_orders=not pilot, p3_causal=not pilot, causal_order=order, accepted2099=accepted_scale)
            for failure in ((None, stage, "threshold_budget") if scale else (None, stage if pilot else "target_p3")):
                outcomes, selected = {}, []
                with closing(sqlite3.connect(":memory:")) as db:
                    for step in self.steps:
                        name = step.get("id") or step.get("name") or step["uses"].split("@")[0]
                        condition = step.get("if", "success()").removeprefix("${{").removesuffix("}}").strip()
                        terms = list(token.finditer(condition))
                        self.assertEqual("".join(t[0] for t in terms), re.sub(r"\s+", "", condition))
                        ok = "failure" not in outcomes.values()
                        sql, args = [], []
                        for term in terms:
                            op = term[0]
                            if op in operators:
                                sql.append(operators[op])
                            else:
                                sql.append("?")
                                if term[1]:
                                    args.append(flags[term[1]])
                                elif term[2]:
                                    args.append(outcomes[term[2]])
                                elif op in ("always()", "success()"):
                                    args.append(op == "always()" or ok)
                                else:
                                    args.append(op.strip("'"))
                        enabled = db.execute("SELECT " + " ".join(sql), args).fetchone()[0]
                        if enabled and (ok or "always()" in condition):
                            selected.append(name)
                            outcomes[name] = "failure" if name == failure else "success"
                        else:
                            outcomes[name] = "skipped"
                planned = [name for name in expected if not failure or name not in ("Selar a conclusão da candidata e separar os estados","target_p1","target_compare")]
                if pilot:
                    planned = expected[:6] + [
                        "Compilar o runtime admitido para a repetição incremental", stage,
                        "Publicar o recibo agregado da prova do piso" if proof else "Publicar o censo agregado do painel" if panel else "Publicar recibo agregado da entrada de grupos" if groups else "Publicar somente o recibo agregado do contraste" if contrast else "Publicar recibo diagnóstico e último corte conferido do P5",
                        "Descartar a cópia privada da tentativa",
                    ]
                if parity:
                    planned = expected[:6] + [stage, "Publicar recibo agregado das etapas 3 e 4", "Descartar a cópia privada da tentativa"]
                if scale:
                    planned = expected[:6] + ["threshold_budget", stage, "Publicar recibo agregado do 40k aceito" if accepted_scale else "Publicar recibo agregado do confronto 20k", "Descartar a cópia privada da tentativa"]
                    if accepted_scale and profile != "none":
                        planned.insert(-1,"Publicar decisões sintéticas instrumentadas do 40k")
                    if failure == "threshold_budget":
                        planned = expected[:6] + ["threshold_budget", "Descartar a cópia privada da tentativa"]
                self.assertEqual(selected, planned, (order, failure))
        prepare = next(s for s in self.steps if s.get("id") == "target_prepare")
        self.assertLess(prepare["run"].index("bash scripts/incremental-admitted-build.sh"),
                        prepare["run"].index("bash scripts/incremental-p3-reference-build.sh"))

    def test_paired_diagnostic_cannot_accept_an_unexplained_scientific_result(self):
        import json
        import os
        import subprocess
        import sys
        import tempfile
        import textwrap
        cleanup = next(s for s in self.steps if s.get("name") == "Descartar a cópia privada da tentativa")
        script = textwrap.dedent(cleanup["run"].split("<<'PYTHON'\n")[1].split("\nPYTHON")[0])
        rows = [{"pairedCausality":{"historicalReproduction":True, "acceptanceEvaluated":False,
                                    "cuts":[{} for _ in range(8)]}} for _ in range(3)]
        receipt = dict(schema="V9_DEV_INCREMENTAL_10K_ORDERS_P3_V1", measured=True, sourceFdrWithinLimit=True,
                       historicalPairParity=False, requiresCausalComparison=True, acceptanceEvaluated=False, rounds=rows)
        with tempfile.TemporaryDirectory() as tmp:
            def evaluate(mode):
                (Path(tmp) / "v9-incremental-orders.json").write_text(json.dumps(receipt))
                return subprocess.run([sys.executable, "-c", script], capture_output=True, text=True,
                                      env={**os.environ, "RUNNER_TEMP":tmp, "JORNADA_P3_CAUSAL":mode})
            self.assertNotEqual(evaluate("false").returncode, 0)
            diagnostic = evaluate("true")
            self.assertEqual(diagnostic.returncode, 0, diagnostic.stderr)
            self.assertIn("ACCEPTANCE_NOT_EVALUATED", diagnostic.stdout)
            rows[1]["pairedCausality"]["historicalReproduction"] = False
            self.assertNotEqual(evaluate("true").returncode, 0)
            receipt["sourceFdrWithinLimit"] = False
            self.assertNotEqual(evaluate("false").returncode, 0)

    def test_artifact_is_exact_receipt_and_physical_failure_is_not_ignored(self):
        repeat, paired, target, a, c, b, orders, pilot, contrast, groups, panel, proof, parity, threshold_contrast, accepted_scale, decisions, upload = [s for s in self.steps if "upload-artifact@" in s.get("uses", "")]
        self.assertEqual(decisions["with"]["path"], "${{ runner.temp }}/decisions-1931/cut-*.json.gz")
        self.assertEqual(decisions["with"]["retention-days"], "90")
        self.assertEqual(decisions["with"]["if-no-files-found"], "error")
        self.assertIn("steps.accepted_scale.outcome == 'failure'", decisions["if"])
        self.assertEqual(parity["with"]["path"], "${{ runner.temp }}/threshold-parity.json")
        self.assertIn("steps.threshold_parity.outcome == 'failure'", parity["if"])
        self.assertEqual(proof["with"]["path"], "${{ runner.temp }}/lower38-proof.json")
        self.assertIn("steps.lower_proof.outcome == 'failure'", proof["if"])
        self.assertEqual(panel["with"]["path"], "${{ runner.temp }}/lower38-panel.json")
        self.assertEqual(panel["with"]["if-no-files-found"], "error")
        self.assertIn("steps.lower_panel.outcome == 'failure'", panel["if"])
        self.assertEqual(groups["with"]["path"], "${{ runner.temp }}/p5-groups.json")
        self.assertIn("steps.group_study.outcome == 'failure'", groups["if"])
        self.assertEqual(contrast["with"]["path"], "${{ runner.temp }}/p5-contrast.json")
        self.assertEqual(contrast["with"]["if-no-files-found"], "error")
        self.assertIn("steps.contrast.outcome == 'failure'", contrast["if"])
        self.assertEqual(pilot["with"]["path"], "${{ runner.temp }}/p5-b40-receipt.json")
        self.assertEqual(pilot["with"]["if-no-files-found"], "error")
        self.assertIn("steps.p5.outcome == 'failure'", pilot["if"])
        self.assertIn("always() && inputs.p3_causal", target["if"])
        self.assertEqual(target["with"]["path"].splitlines(), [
            "${{ runner.temp }}/p3-progress-${{ inputs.causal_order }}-P1.json",
            "${{ runner.temp }}/p3-progress-${{ inputs.causal_order }}-P3.json",
            "${{ runner.temp }}/p3-progress-${{ inputs.causal_order }}-comparison.json",
            "${{ runner.temp }}/p3-target-${{ inputs.causal_order }}.json"])
        self.assertIn("!inputs.paired_2011", repeat["if"])
        self.assertIn("&& (inputs.paired_2011 || inputs.paired_processor) &&", paired["if"])
        self.assertIn("!inputs.paired_processor", repeat["if"])
        self.assertEqual(paired["with"]["path"], "${{ runner.temp }}/${{ inputs.paired_processor && 'p3-paired-processor.json' || 'p3-paired-2011.json' }}")
        self.assertEqual(paired["with"]["if-no-files-found"], "error")
        for letter, step, following in zip("ACB", [a,c,b], ["order_c","order_b","order_summary"]):
            ids = [x.get("id") for x in self.steps]
            self.assertLess(ids.index("order_"+letter.lower()), self.steps.index(step))
            self.assertLess(self.steps.index(step), ids.index(following))
            self.assertIn("steps.order_"+letter.lower()+".outcome == 'success'", step["if"])
            self.assertEqual(step["with"]["path"], "${{ runner.temp }}/v9-incremental-order-"+letter+".json")
            self.assertEqual(step["with"]["if-no-files-found"], "error")
            if following != "order_summary":
                self.assertIn("steps."+step["id"]+".outcome == 'success'", self.steps[ids.index(following)]["if"])
        # Enumerate the reachable steps independently of their timeout declarations.
        active = [s for s in self.steps if "if" not in s or
                  ("inputs.incremental_10k_orders" in s["if"] and "!inputs.incremental_10k_orders" not in s["if"]) or
                  s["name"] in ("Descartar a cópia privada da tentativa", "Compilar o runtime admitido para a repetição incremental")]
        import re
        budgets = [re.fullmatch(r"(?:\$\{\{ inputs.incremental_10k_orders && )?(\d+)(?: \|\| 120 \}\})?", s["timeout-minutes"])
                   for s in active]
        self.assertTrue(all(budgets))
        self.assertEqual(sum(int(limit[1]) for limit in budgets), 330)
        self.assertEqual(orders["with"]["path"], "${{ runner.temp }}/v9-incremental-orders.json")
        self.assertEqual(orders["if"], "always() && inputs.incremental_10k_orders && steps.order_summary.outcome == 'success'")
        self.assertEqual(orders["with"]["if-no-files-found"], "error")
        self.assertEqual(repeat["with"]["path"], "${{ runner.temp }}/v9-incremental-repeat.json")
        self.assertEqual(repeat["with"]["if-no-files-found"], "error")
        self.assertIn("!inputs.incremental_1k", upload["if"])
        self.assertIn("!inputs.incremental_10k_orders", repeat["if"])
        self.assertEqual(upload["with"]["path"], "${{ runner.temp }}/e2e-integral-dev.json")
        self.assertEqual(upload["with"]["if-no-files-found"], "error")
        self.assertTrue(all("continue-on-error" not in step for step in self.steps))
        physical, = [s for s in self.steps if s.get("id") == "http"]
        self.assertEqual(physical["env"]["JORNADA_E2E_HTTP_VOLUME_COUNT"], "1000")
        self.assertIn("--profile e2e --allow-reset e2e", physical["run"])

    def test_workflow_only_removes_attempt_owned_volumes(self):
        job = self.workflow["jobs"]["dev-1k"]
        namespace = "jornada-e2e-${{ github.run_id }}-${{ github.run_attempt }}"
        self.assertEqual(job["env"]["COMPOSE_PROJECT_NAME"], namespace)
        self.assertEqual(job["env"]["JORNADA_SQL_CONTAINER_NAME"], namespace + "-sql")
        self.assertEqual(job["env"]["JORNADA_SQL_VOLUME_NAME"], namespace + "-data")
        cleanup, = [s for s in self.steps if s.get("id") == "cleanup"]
        self.assertIn("steps.isolation.outcome == 'success'", cleanup["if"])
        self.assertNotIn("--volumes", cleanup["run"])
        self.assertIn('for volume in "$JORNADA_SQL_VOLUME_NAME"', cleanup["run"])
        self.assertLess(cleanup["run"].index('[[ "$owner" == "$COMPOSE_PROJECT_NAME" ]]'),
                        cleanup["run"].index('docker volume rm "$volume"'))

    def test_all_compose_named_volumes_are_isolated_per_attempt(self):
        compose = (ROOT / "Solution/docker-compose.yml").read_text(encoding="utf-8")
        job = self.workflow["jobs"]["dev-1k"]
        namespace = "jornada-e2e-${{ github.run_id }}-${{ github.run_attempt }}"
        isolation, = [s for s in self.steps if s.get("id") == "isolation"]
        cleanup, = [s for s in self.steps if s.get("id") == "cleanup"]
        volumes = {
            "JORNADA_SQL_VOLUME_NAME": ("jornada_sql_data", "data"),
            "JORNADA_BRONZE_VOLUME_NAME": ("jornada_bronze", "bronze"),
            "JORNADA_STAGING_1_VOLUME_NAME": ("jornada_staging_1", "staging-1"),
            "JORNADA_STAGING_2_VOLUME_NAME": ("jornada_staging_2", "staging-2"),
            "JORNADA_LOGS_1_VOLUME_NAME": ("jornada_logs_1", "logs-1"),
            "JORNADA_LOGS_2_VOLUME_NAME": ("jornada_logs_2", "logs-2"),
            "JORNADA_NODE_DATA_1_VOLUME_NAME": ("jornada_node_data_1", "node-1"),
            "JORNADA_NODE_DATA_2_VOLUME_NAME": ("jornada_node_data_2", "node-2"),
        }
        for key, (legacy, suffix) in volumes.items():
            with self.subTest(volume=legacy):
                self.assertIn("  " + legacy + ':\n    name: "${' + key + ':-' + legacy + '}"', compose)
                self.assertEqual(job["env"][key], namespace + "-" + suffix)
                self.assertIn('"$' + key + '"', isolation["run"])
                self.assertIn('"$' + key + '"', cleanup["run"])
        self.assertIn('for volume in', isolation["run"])
        self.assertIn('for volume in', cleanup["run"])
        self.assertIn('[[ "$owner" == "$COMPOSE_PROJECT_NAME" ]]', cleanup["run"])
        self.assertIn('docker volume rm "$volume"', cleanup["run"])
        self.assertNotIn("--volumes", cleanup["run"])

    def test_canonical_ibge_generator_is_used_only_for_dev_http_bridge(self):
        # Never replace the historical AA01 1k fixture, or touch scientific seed42.
        import subprocess
        import sys
        job = self.workflow["jobs"]["dev-1k"]
        http, = [s for s in self.steps if s.get("id") == "http"]
        self.assertEqual(http["env"]["JORNADA_E2E_IBGE_1K"], "true")
        self.assertEqual(http["env"]["JORNADA_E2E_HTTP_VOLUME_COUNT"], "1000")
        local = (ROOT / "Solution/scripts/local-e2e.sh").read_text(encoding="utf-8")
        bridge = (ROOT / "Solution/scripts/v9-e2e-ibge-http.sh").read_text(encoding="utf-8")
        verify = (ROOT / "Solution/scripts/v9-e2e-ibge-bridge-preflight.py").read_text(encoding="utf-8")
        evidence = (ROOT / "Solution/scripts/e2e-integral-dev-evidence.py").read_text(encoding="utf-8")
        self.assertIn('source "$ROOT/scripts/v9-e2e-ibge-http.sh"', local)
        self.assertIn("scripts/v9-http-volume-fixture.py", local)
        self.assertIn("generate-ingestion", bridge)
        self.assertIn("Jornada.Linkage.SyntheticCorpus.csproj", bridge)
        self.assertIn('--population-profile demographic-primary', bridge)
        self.assertIn('--people 1000 --seed 355 --error-profile clean', bridge)
        self.assertIn("data/reference/ibge-nomes-2022", bridge)
        self.assertIn("data/reference/synthetic-birth-sp/", bridge)
        self.assertIn("bridge-truth.jsonl", verify)
        self.assertIn('"allowedForScoring") is False', verify)
        self.assertIn('"ibgeSyntheticHttp"', evidence)
        self.assertIn("HASHBYTES('SHA2_256'", bridge)
        self.assertIn('po.codigo_pessoa_origem + NCHAR(10)', bridge)
        self.assertIn("silverSourceIdentitySetsVerified", evidence)
        self.assertIn('verify_ibge_http_lineage(directory, ibge, sha) is True', evidence)
        self.assertIn('V9_E2E_IBGE_HTTP_1K_V2', evidence)
        self.assertIn("v9-e2e-ibge-http-lineage.py", bridge)
        self.assertIn("bronze.entrega_arquivo b", bridge)
        self.assertIn("e.payload_sha256=b.payload_sha256", bridge)
        self.assertIn("b.tamanho_bytes=e.bytes_recebidos", bridge)
        self.assertIn("l.status=N'PROCESSADO'", bridge)
        self.assertIn("http-delivery-ledger-private.jsonl", bridge)
        self.assertIn("rm -rf -- \"$bridge_root\"", bridge)
        self.assertIn("SHA256_UTF16LE_LF_SORTED_OPAQUE_SOURCE_V1", verify)
        self.assertNotIn("TRAIN", bridge)
        self.assertNotIn("TEST", bridge)
        self.assertIn("rm -rf -- .local/e2e/bronze", (ROOT / ".github/workflows/jornada-e2e-integral-v9-dev.yml").read_text(encoding="utf-8"))
        self.assertIn(".local/e2e/ibge-1k", (ROOT / ".github/workflows/jornada-e2e-integral-v9-dev.yml").read_text(encoding="utf-8"))
        subprocess.run(["bash", "-n", str(ROOT / "Solution/scripts/v9-e2e-ibge-http.sh")], check=True)
        subprocess.run([sys.executable, "-m", "unittest",
                        "Solution/tests/scripts/test_v9_e2e_ibge_bridge_preflight.py"],
                       cwd=ROOT, check=True, stdout=subprocess.DEVNULL)

    def test_e2e_grouping_oracle_is_required_and_noncertifying(self):
        workflow = (ROOT / ".github/workflows/jornada-pr-required-fast.yml").read_text(
            encoding="utf-8")
        script = (ROOT / "Solution/scripts/e2e-v9-grouping-oracle.py").read_text(
            encoding="utf-8")
        self.assertIn("test_e2e_v9_grouping_oracle.py", workflow)
        self.assertIn("test_e2e_v9_bridge_staging_reconcile.py", workflow)
        self.assertIn("test_v9_e2e_ibge_http_lineage.py", workflow)
        self.assertIn("test_v9_e2e_run_http_receipt_compare.py", workflow)
        self.assertIn("test_v9_e2e_dev_composite_reconcile.py", workflow)
        composed = (ROOT / "Solution/scripts/v9-e2e-dev-composite-reconcile.py").read_text(
            encoding="utf-8")
        self.assertIn("BRIDGE.reconcile(root, staging_path,", composed)
        self.assertIn("RUN.compare(preflight, http, sql, staging,", composed)
        self.assertIn('"sourceSqlRuntimeAuthenticatedExternally": False', composed)
        self.assertIn('"httpRunExecutionAuthenticatedExternally": False', composed)
        self.assertIn('"E2E_INTEGRAL_PASS": False', composed)
        self.assertIn("test_v9_verify_campaign38_saved_artifacts.py", workflow)
        local_check = (ROOT / "Solution/scripts/v9-verify-campaign38-saved-artifacts.py").read_text(
            encoding="utf-8")
        self.assertIn("hashlib.sha256()", local_check)
        self.assertIn("archive.testzip() is None", local_check)
        self.assertIn("_pins.WINNER_SHA", local_check)
        self.assertIn('"storageDurabilityIndependentlyVerified": False', local_check)
        self.assertIn('"nasCertified": False', local_check)
        self.assertIn('"E2E_INTEGRAL_PASS": False', local_check)
        cmp = (ROOT / "Solution/scripts/v9-e2e-run-http-receipt-compare.py").read_text(
            encoding="utf-8")
        self.assertIn("LINEAGE.verify(preflight, http, commit)", cmp)
        self.assertIn("sqlRunTerminalVerified", cmp)
        self.assertIn("sourceDeliveryIdMatches", cmp)
        self.assertIn('"sourceSqlRuntimeAuthenticatedExternally": False', cmp)
        self.assertIn('"httpRunExecutionAuthenticatedExternally": False', cmp)
        self.assertIn('sql["runId"]', cmp)
        join = (ROOT / "Solution/scripts/e2e-v9-bridge-staging-reconcile.py").read_text(
            encoding="utf-8")
        self.assertIn("PREFLIGHT.verify(root)", join)
        self.assertIn("ORACLE.compare_groupings(", join)
        self.assertIn('staged.get("schema") == ORACLE.STAGING_SCHEMA_V2', join)
        self.assertIn('staged.get("sourceSetSha256Utf16le") == bridge["sourceSetSha256Utf16le"]', join)
        self.assertIn('receipt["sourceSetDigestValidated"] is True', join)
        self.assertIn('STAGING_SCHEMA_V2 = "E2E_V9_GROUPING_LINKAGE_ONLY_DEV_V2"', script)
        self.assertIn('"sourceSetSha256Utf16le"', script)
        self.assertIn('"RECONCILED_OFFLINE_NOT_CERTIFIED"', join)
        self.assertIn('"linkageSqlRunProvenanceCertified": False', join)
        self.assertIn('"bridgeToSqlHttpDeliveryProven": False', join)
        self.assertIn('"status": "MEASURED_NOT_CERTIFIED"', script)
        self.assertIn('"E2E_NUCLEO_PASS": False', script)
        self.assertIn('"scientificValidation": False', script)

    def test_resultado_api_e2e_receipt_reconciles_payload_and_lots(self):
        import subprocess
        import sys
        local = (ROOT / "Solution/scripts/local-e2e.sh").read_text(encoding="utf-8")
        script = (ROOT / "Solution/scripts/e2e-resultado-entrega.py").read_text(encoding="utf-8")
        evidence = (ROOT / "Solution/scripts/e2e-integral-dev-evidence.py").read_text(encoding="utf-8")
        self.assertIn('"$retransmission_name" "$id2" "$OUT/resultado-api-evidence.json" "$retransmission_package"', local)
        self.assertIn('package="$retransmission_package" filename="$retransmission_name" post_delivery', local)
        self.assertIn('hashlib.sha256()', script)
        self.assertIn('"payloadSha256"', script)
        self.assertIn('"bytesRecebidos"', script)
        self.assertIn('result.get("payloadSha256Verified") is True', evidence)
        self.assertIn('result.get("payloadBytesVerified") is True', evidence)
        self.assertIn('result.get("resumoItensConsistente") is True', evidence)
        for scenario in ('request("tipoBeneficio", filename, 403',
                         'request("cabecalhosAmbiguos", filename, 400'):
            self.assertIn(scenario, script)
        for code in ('"tipoBeneficio": 403', '"cabecalhosAmbiguos": 400'):
            self.assertIn(code, evidence)
        subprocess.run([sys.executable, "-m", "unittest",
                        "Solution/tests/scripts/test_e2e_resultado_entrega_contract.py"],
                       cwd=ROOT, check=True, stdout=subprocess.DEVNULL)

    def test_semiblind_http_contract_separates_complete_from_incomplete(self):
        # #612 is residual SQL selectivity, not a mandatory-name rule.
        # These scenarios guard only the in-memory HTTP serialization contract.
        http = (ROOT / "Solution/tests/Jornada.Tests/Unit/SemiblindIdentityHttpTests.cs").read_text(
            encoding="utf-8")
        for scenario in ("complete_empty", "incomplete_no_pass",
                         "incomplete_fanout", "incomplete_timeout"):
            self.assertIn('[TestCase("' + scenario + '", HttpStatusCode.OK)]', http)
        for field in ("busca_completa", "motivo_incompletude", "nenhumDestes"):
            self.assertIn('GetProperty("' + field + '")', http)
        for reason in ("NoEligiblePass", "FanoutLimitExceeded", "Timeout"):
            self.assertIn("SemiblindRetrievalReasons." + reason, http)
        self.assertIn('payload.TryGetProperty("score", out _)', http)
        self.assertIn('payload.TryGetProperty("pessoaUuid", out _)', http)
        gate = (ROOT / "Solution/src/Jornada.Api/SemiblindSearchActivationGate.cs").read_text(
            encoding="utf-8")
        self.assertIn('!string.IsNullOrWhiteSpace(databaseName)', gate)
        self.assertIn('"Development", StringComparison.Ordinal', gate)

    def test_semiblind_selectivity_sql_probe_is_real_but_optional(self):
        # #612: SQL proof is source-backed, but not a PASS unless physically run.
        source = (ROOT / "Solution/tests/Jornada.Integration.Tests/Integration/"
                  "BlockingProjectionSqlServerTests.cs").read_text(encoding="utf-8")
        self.assertIn("JORNADA_TEST_SQL_CONNECTION", source)
        self.assertIn("new ParsedPackage(manifest, [person, secondPerson], [])", source)
        self.assertIn("SemiblindCandidatePassPlanner.Plan(motherBirthRuleset, noPersonName)", source)
        self.assertIn("maxCandidates: 1", source)
        self.assertIn("MaxCandidatesPerBlock", source)
        self.assertIn('Does.Contain("combined-neighbor-year")', source)
        self.assertIn("SemiblindCandidatePassPlanner.Plan(ruleset, noEvidence)", source)
        self.assertIn("Assert.That(noMatches, Is.Empty)", source)
        # Explicit #612 residual example must be executed against real SQL.
        self.assertIn('"INTEGRATION-SEMIBLIND-FIRST-MOTHER-DOB"', source)
        self.assertIn('LinkageBlockingPass.Create("first-mother-dob"', source)
        for feature in ("BlockingFeatureNames.FirstName",
                        "BlockingFeatureNames.MotherFullName",
                        "BlockingFeatureNames.BirthDay",
                        "BlockingFeatureNames.BirthMonth",
                        "BlockingFeatureNames.BirthYear"):
            self.assertIn(feature, source)
        self.assertIn('"María"', source)
        self.assertIn('"Beatriz"', source)
        self.assertIn("BlockingRuleSetCandidatePlanner.Plan(", source)
        self.assertIn("Does.Not.Contain(\"Beatriz Soares Teste\")", source)
        self.assertIn("Does.Not.Contain(\"María Silva Teste\")", source)
        self.assertIn(".Intersect(preciseBeatriz.Select(p => p.PessoaUuid))", source)
        self.assertNotIn("SemiblindIdentitySearch:Enabled=true", source)

    def test_semiblind_pr_sql_evidence_is_ephemeral_and_non_certifying(self):
        # #612: SQL evidence must use a local Development-only connection, not
        # a new security policy exception for an arbitrary CI workflow.
        workflow = (ROOT / ".github/workflows/jornada-semiblind-sql-pr.yml").read_text(
            encoding="utf-8")
        script = (ROOT / "Solution/scripts/local-semiblind-sql-pr.sh").read_text(
            encoding="utf-8")
        for requirement in (
            "pull_request:",
            "branches: [master]",
            "github.event.pull_request.head.repo.full_name == github.repository",
            'local-ci-start-sql.sh" semiblind-sql-synthetic',
            "dotnet restore Jornada.sln --locked-mode",
            "CREATE DATABASE [JornadaSemiblind_Test_${GITHUB_RUN_ID}]",
            "bash scripts/local-semiblind-sql-pr.sh",
            "--forbid-skipped --minimum-tests 1",
            "test-evidence-gate.py",
            '"prHeadSha": os.environ["EXPECTED_PR_HEAD"]',
            '"testedMergeSha": os.environ["GITHUB_SHA"]',
            '"scientificValidation": False',
            '"institutionalAuthorizationValidated": False',
            '"productiveActivation": False',
            "path: Solution/.local/semiblind-sql/receipt.json",
            "JORNADA_RUNTIME_MODE: DEV",
            "DOTNET_ENVIRONMENT: Development",
            "ASPNETCORE_ENVIRONMENT: Development",
        ):
            self.assertIn(requirement, workflow)
        for requirement in (
            "GITHUB_EVENT_NAME:-",
            "GITHUB_REPOSITORY:-",
            "GITHUB_REF:-",
            "JORNADA_RUNTIME_MODE:-",
            "DOTNET_ENVIRONMENT:-",
            "ASPNETCORE_ENVIRONMENT:-",
            '[[ -z "${JORNADA_TEST_SQL_CONNECTION:-}" ]]',
            "Server=127.0.0.1,1433;",
            "TrustServerCertificate" + "=true;Encrypt" + "=false",
            "JornadaSemiblind_Test_${GITHUB_RUN_ID}",
            "BlockingProjectionSqlServerTests.PersistValidated_publishes_blocking_projection_in_same_processor_path",
            "dotnet test tests/Jornada.Integration.Tests/Jornada.Integration.Tests.csproj",
        ):
            self.assertIn(requirement, script)
        self.assertNotIn("workflow_dispatch:", workflow)
        self.assertNotIn("pull_request_target:", workflow)
        self.assertNotIn("TrustServerCertificate" + "=true", workflow)
        self.assertNotIn("Encrypt" + "=false", workflow)
        self.assertNotIn("Password=", workflow)
        self.assertNotIn("SemiblindIdentitySearch:Enabled=true", workflow + script)
        self.assertNotIn("Solution/.local/semiblind-sql/semiblind.trx", workflow)
        self.assertNotIn("test_v9_standard", workflow + script)

    def test_semiblind_dev_http_uses_real_service_with_fakes_not_sql_e2e(self):
        # #1854: service/endpoint path is real, SQL retriever and policy are not.
        http = (ROOT / "Solution/tests/Jornada.Tests/Unit/SemiblindIdentityHttpTests.cs").read_text(
            encoding="utf-8")
        self.assertIn("Dev_http_real_service_enforces_person_authorization_and_top_five", http)
        self.assertIn("[TestCase(false)]", http)
        self.assertIn("[TestCase(true)]", http)
        self.assertIn("AddSingleton<ISemiblindIdentitySearchService, SemiblindIdentitySearchService>()", http)
        self.assertIn("new RealServiceHttpFakeRetriever(fixture)", http)
        self.assertIn("new RealServiceHttpPersonPolicy(denied)", http)
        for field in ('"nenhumDestes"', '"busca_completa"', '"motivo_incompletude"',
                      '"candidatos"', '"nome_completo"', '"opcaoId"'):
            self.assertIn("GetProperty(" + field + ")", http)
        self.assertIn("new SemiblindIdentitySearchRequest(\n                    null,", http)
        self.assertIn("Assert.That(audit.Successful, Is.EqualTo(1)", http)
        self.assertIn("Is.EquivalentTo(new[]", http)
        self.assertIn("Does.Not.Contain(person.PessoaUuid.ToString())", http)
        self.assertNotIn("JORNADA_TEST_SQL_CONNECTION", http)
        self.assertNotIn("SemiblindIdentitySearch:Enabled=true", http)

    def test_semiblind_real_service_http_pr_proof_is_two_cases_and_no_sql(self):
        # The fast unit-runtime job compiles this TestHost fixture, but does
        # NOT run it; this independent workflow requires 2 physical HTTP tests.
        source = (ROOT / ".github/workflows/jornada-semiblind-http-pr.yml").read_text(
            encoding="utf-8")
        for expected in (
            "pull_request:",
            "branches: [master]",
            "github.event.pull_request.head.repo.full_name == github.repository",
            "EXPECTED_PR_HEAD:",
            "dotnet restore Jornada.sln --locked-mode",
            "Dev_http_real_service_enforces_person_authorization_and_top_five",
            "--forbid-skipped --minimum-tests 2",
            'exact = {"total": 2, "passed": 2, "failed": 0, "skipped": 0, "other": 0}',
            '"realSqlRetrieverValidated": False',
            '"institutionalAuthorizationValidated": False',
            '"productiveActivation": False',
            "path: Solution/.local/semiblind-http/receipt.json",
        ):
            self.assertIn(expected, source)
        self.assertNotIn("workflow_dispatch:", source)
        self.assertNotIn("pull_request_target:", source)
        self.assertNotIn("JORNADA_TEST_SQL_CONNECTION", source)
        self.assertNotIn("Solution/.local/semiblind-http/semiblind-http.trx\n          if-no-files-found", source)

    def test_e2e_receipt_rejects_ambiguous_nonfinite_symlink_and_oversized_json(self):
        # A duplicated PASS key must never hide an earlier FAIL key.
        import importlib.util
        import tempfile

        path = ROOT / "Solution/scripts/e2e-integral-dev-evidence.py"
        spec = importlib.util.spec_from_file_location("integral_dev_evidence_adversarial", path)
        evidence = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(evidence)
        with tempfile.TemporaryDirectory() as temp:
            receipt = Path(temp, "receipt.json")
            self.assertEqual(evidence.read(receipt), {})
            for payload in (
                '{"status":"FAIL","status":"PASS"}',
                '{"cases":[{"auditEvents":0,"auditEvents":1}]}',
                '{"e2eElapsedMs":NaN}',
                '{"e2eElapsedMs":Infinity}',
                "[]",
            ):
                with self.subTest(payload=payload):
                    receipt.write_text(payload, encoding="utf-8")
                    with self.assertRaises(ValueError):
                        evidence.read(receipt)
            receipt.write_text('{"status":"PASS"}', encoding="utf-8")
            self.assertEqual(evidence.read(receipt), {"status": "PASS"})
            alias = Path(temp, "alias.json")
            alias.symlink_to(receipt)
            with self.assertRaises(ValueError):
                evidence.read(alias)
            receipt.write_text(" " * (evidence.MAX_RECEIPT_BYTES + 1), encoding="utf-8")
            with self.assertRaises(ValueError):
                evidence.read(receipt)

    def test_disabled_search_requires_config_process_and_three_audited_empty_denials(self):
        import runpy
        verify = runpy.run_path(str(ROOT / "Solution/scripts/e2e-integral-dev-evidence.py"))["disabled_search_verified"]
        config = {"SemiblindIdentitySearch": {"Enabled": False}}
        cases = [dict(case=name, httpStatus=status, responseBytes=0, auditEvents=1, correlationId=name)
                 for name, status in (("missing_auth", 401), ("missing_scope", 403), ("disabled", 503))]
        receipt = dict(scope="SEMIBLIND_DEV_ACCESS_DENIALS", sha="a", processEnabled=False, cases=cases)
        self.assertTrue(verify(receipt, "a", config))
        for invalid in ({}, {"SemiblindIdentitySearch": {"Enabled": True}}):
            self.assertFalse(verify(receipt, "a", invalid))
        for delta in ({"processEnabled": True}, {"processEnabled": None}, {"sha": "b"}, {"cases": cases[:2]}):
            self.assertFalse(verify(receipt | delta, "a", config))
        for delta in ({"responseBytes": 1}, {"auditEvents": 0}, {"httpStatus": 200}, {"correlationId": "missing_auth"}):
            self.assertFalse(verify(receipt | {"cases": cases[:2] + [cases[2] | delta]}, "a", config))

    def test_typed_apoio_requires_both_resources_and_every_measurement_in_this_attempt(self):
        import runpy
        verify = runpy.run_path(str(ROOT / "Solution/scripts/e2e-integral-dev-evidence.py"))["typed_apoio_receipt"]
        receipt = dict(schema="APOIO_TIPO_HTTP_V1", sha="a", run="1", attempt="2", resources=["AA01", "CRA1"],
                       bronzeSilverGoldServing=2, identicalReplays=2, processedStatuses=2, authorizedResults=2,
                       scopedDenials=4)
        self.assertTrue(verify(receipt, "a", "1", "2"))
        for key in receipt:
            with self.subTest(key=key):
                self.assertFalse(verify({k: v for k, v in receipt.items() if k != key}, "a", "1", "2"))
        for delta in ({"attempt": "1"}, {"sha": "b"}, {"run": "2"}, {"resources": ["AA01", "AA01"]},
                      {"scopedDenials": 3}, {"bronzeSilverGoldServing": 1}):
            self.assertFalse(verify(receipt | delta, "a", "1", "2"))

    def test_missing_receipts_never_approve_the_milestones(self):
        import importlib.util
        import tempfile
        from unittest.mock import patch

        script = ROOT / "Solution/scripts/e2e-integral-dev-evidence.py"
        spec = importlib.util.spec_from_file_location("integral_dev_evidence", script)
        evidence = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(evidence)
        sha = "a" * 40
        with tempfile.TemporaryDirectory() as temp:
            env = {key + "_STEP": "success" for key in (
                "ADMISSION", "CHECKOUT", "CUSTODY", "ISOLATION", "HTTP", "CONTRACTS", "APOIO", "RUNTIME", "CLEANUP", "FULL_1K")}
            env.update(RUNNER_TEMP=temp, GITHUB_SHA=sha, GITHUB_RUN_ID="1", GITHUB_RUN_ATTEMPT="2",
                       GITHUB_JOB="dev-1k", GITHUB_REF="refs/heads/master", GITHUB_EVENT_NAME="workflow_dispatch",
                       GITHUB_REPOSITORY="lucianox777/Jornada", GITHUB_STEP_SUMMARY=str(Path(temp, "summary.md")))
            with patch.dict("os.environ", env), patch.object(evidence, "OUT", Path(temp)):
                self.assertEqual(evidence.main(), 1)
            receipt = json.loads(Path(temp, "e2e-integral-dev.json").read_text())
            self.assertFalse(receipt["E2E_NUCLEO_PASS"])
            self.assertFalse(receipt["E2E_INTEGRAL_PASS"])
            self.assertTrue(receipt["failedOrMissing"])
            rows = {row.get("measurement"): row for row in receipt["coverage"]}
            for measurement in ("counts", "ibgeSyntheticHttp", "resultadoHttp", "semiblindHttpDenials"):
                self.assertEqual(rows[measurement]["status"], "NAO_VALIDADO")
            self.assertTrue(all(row["sha"] == sha for row in receipt["coverage"]))
            self.assertEqual({row["scope"] for row in receipt["coverage"] if row["status"] == "BLOQUEADO"},
                             {"nucleo", "busca_semicega"})
            # #612 is residual selectivity/completeness, not mandatory-name policy;
            # #539 is the separate institution/attribute visibility gate.
            integral = [row for row in receipt["coverage"]
                        if row.get("scope") == "integral" and row["status"] == "NAO_VALIDADO"]
            self.assertEqual(len(integral), 3)
            busca = [row for row in receipt["coverage"] if row.get("scope") == "busca_semicega"]
            self.assertTrue(any("#1854/#612" in row["reason"]
                                and "busca_completa" in row["reason"] for row in busca))
            self.assertTrue(any("#1854/#539/#378" in row["reason"]
                                and "pessoa restrita" in row["reason"] for row in busca))
            self.assertFalse(any("#1348" in row["reason"] for row in integral))
