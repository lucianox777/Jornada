#!/usr/bin/env python3
"""Read-only audit of master branch protection and active repository rulesets.

Unknown permissions or API failures are NOT evidence of protection.
No API writes, no GitHub Actions dispatch, no merge.
"""
import argparse
import json
import os
import urllib.error
import urllib.request

REQUIRED = frozenset({"unit-runtime", "security-guards", "deterministic-build"})


def request_json(repo, endpoint, token):
    req = urllib.request.Request(
        "https://api.github.com/repos/" + repo + endpoint,
        headers={"Accept": "application/vnd.github+json",
                 "Authorization": "Bearer " + token,
                 "X-GitHub-Api-Version": "2022-11-28"},
    )
    with urllib.request.urlopen(req, timeout=15) as response:
        return json.load(response)


def evaluate(protection, rulesets, effective_rules=None):
    """Return an audit, never infer protection from workflow definitions."""
    sources = []
    classic_contexts = set()
    checks = protection.get("required_status_checks") if isinstance(protection, dict) else None
    if isinstance(checks, dict):
        # GitHub exposes both legacy contexts and app-bound checks.
        # A partial legacy list must not hide required checks in the latter.
        legacy = checks.get("contexts")
        bound = checks.get("checks")
        # Malformed API payloads are unknown, never evidence of protection.
        legacy = legacy if isinstance(legacy, list) else []
        bound = bound if isinstance(bound, list) else []
        contexts = {name for name in legacy if isinstance(name, str) and name}
        contexts.update(
            item["context"] for item in bound
            if isinstance(item, dict)
            and isinstance(item.get("context"), str)
            and item["context"]
        )
        sources.append(("branch_protection", contexts))
        classic_contexts = contexts
    for ruleset in rulesets if isinstance(rulesets, list) else []:
        if not isinstance(ruleset, dict) or ruleset.get("enforcement") != "active":
            continue
        # A ruleset's list metadata does not expose rules or full ref conditions.
        # Never infer master coverage from its name or enforcement alone.
    # This endpoint is scoped by GitHub to active rules applying to master.
    # Repository list metadata above never establishes that scope.
    effective_contexts = set()
    effective_valid = isinstance(effective_rules, list)
    for rule in effective_rules if effective_valid else []:
        if not isinstance(rule, dict):
            effective_valid = False
            break
        if rule.get("type") != "required_status_checks":
            continue
        parameters = rule.get("parameters")
        checks_list = parameters.get("required_status_checks") if isinstance(parameters, dict) else None
        if not isinstance(checks_list, list) or any(
                not isinstance(item, dict) or not isinstance(item.get("context"), str)
                or not item["context"] for item in checks_list):
            effective_valid = False
            break
        effective_contexts.update(item["context"] for item in checks_list)
    if effective_valid:
        sources.append(("effective_branch_rules", effective_contexts))
    else:
        effective_contexts.clear()
    return {"verified": any(REQUIRED <= contexts for _, contexts in sources),
            "observed_classic_contexts": sorted(classic_contexts),
            "missing_classic_contexts": sorted(REQUIRED - classic_contexts),
            "observed_effective_contexts": sorted(effective_contexts),
            "missing_effective_contexts": sorted(REQUIRED - effective_contexts),
            "required_contexts": sorted(REQUIRED),
            "verified_sources": [name for name, contexts in sources if REQUIRED <= contexts],
            "rulesets_require_manual_scope_review": bool(rulesets),
            "classic_strict_setting": checks.get("strict") if isinstance(checks, dict) else None,
            "scope": "required_checks_only_not_full_merge_protection"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default="lucianox777/Jornada")
    args = parser.parse_args()
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("UNKNOWN: GITHUB_TOKEN missing; protection not verified")
    for endpoint, label in (("/branches/master/protection", "branch_protection"),
                            ("/rulesets", "repository_rulesets")):
        try:
            payload = request_json(args.repo, endpoint, token)
        except urllib.error.HTTPError as exc:
            if label == "branch_protection" and exc.code == 404:
                protection = None
                continue
            # Only the endpoint label and HTTP status are emitted; never print tokens,
            # response bodies, headers or request URLs.
            raise SystemExit(f"UNKNOWN: {label} API returned HTTP {exc.code}") from None
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            raise SystemExit(f"UNKNOWN: {label} API inaccessible ({type(exc).__name__})") from None
        if label == "branch_protection":
            protection = payload
        else:
            rulesets = payload
    result = evaluate(protection, rulesets)
    if not result["verified"]:
        try:
            effective_rules = request_json(args.repo, "/rules/branches/master", token)
        except urllib.error.HTTPError as exc:
            raise SystemExit(f"UNKNOWN: effective_branch_rules API returned HTTP {exc.code}") from None
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            raise SystemExit(f"UNKNOWN: effective_branch_rules API inaccessible ({type(exc).__name__})") from None
        result = evaluate(protection, rulesets, effective_rules)
    print(json.dumps(result, sort_keys=True))
    if not result["verified"]:
        raise SystemExit("UNVERIFIED: required checks not proven by classic protection or effective branch rules")


if __name__ == "__main__":
    main()
