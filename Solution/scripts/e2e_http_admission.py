"""Explicit admission for the protected integral dispatch, shared with the Runner."""
import json
from pathlib import Path
import re
from e2e_http_cohort import INPUT_FINGERPRINT, VERSION_DIGEST, require


def admit_dispatch(env):
    contract = json.loads(Path(__file__).with_name("e2e-http-10k-admission.json").read_bytes())
    require(all(env.get(k, "") == v for k, v in contract.items()), "DISPATCH_SCOPE")
    sha = env.get("GITHUB_SHA", "")
    require(re.fullmatch("[0-9a-f]{40}", sha) and sha == env.get("JORNADA_E2E_EXACT_SHA") ==
            env.get("GITHUB_WORKFLOW_SHA"), "DISPATCH_SHA")


def admit(env, receipt):
    admit_dispatch(env)
    require((receipt.get("inputFingerprint"), receipt.get("originalVersionsDigest"),
             receipt.get("baseIdentities"), receipt.get("versions")) ==
            (INPUT_FINGERPRINT, VERSION_DIGEST, 10000, 23204), "DISPATCH_CORPUS")
