"""Check the operational queue on the two HTTP waves in the disposable CI gate."""
import incremental_cpf_review as cpf_review
import json
import os
from pathlib import Path
import runpy
import subprocess
import uuid

from incremental_factual_apis import verify
from v9_corpus_parity import admission_receipt

SCRIPTS = Path(__file__).resolve().parent
repeat = runpy.run_path(str(SCRIPTS / "v9-incremental-repeat.py"))
http = repeat["http"]
WINNER = "6655a82cdda7f46f95896ce0a9abe26cc17ff290665a8347adb1a13683ec68ee"


def main():
    root = Path(os.environ["JORNADA_V9_E2E_PRIVATE_ROOT"])
    fixture = root / "fixture"
    attempt = uuid.UUID(os.environ["JORNADA_V9_DEV_ATTEMPT"])
    http.API = os.environ["ASPNETCORE_URLS"]
    http.require(http.API == "http://127.0.0.1:5090", "PHYSICAL_GATE_LISTENER")
    pre = http.get_json(fixture / "delivery-preflight-receipt.json")
    order = [(g["wave"], p["manager"], p["zipSha256"]) for g in pre["packagesByWave"]
             for p in sorted(g["packages"], key=lambda p: p["manager"])]
    parity = admission_receipt(fixture, order, factual=True)
    http.require(len(order) == 8 and pre["baseIdentities"] == 1000, "PHYSICAL_GATE_CORPUS")
    cuts = []
    reviews = []
    final_rows = None

    def publish(ordinal, wave, item, observed):
        nonlocal final_rows
        http.require(order[ordinal - 1] == (wave, item["manager"], item["zipSha256"]), "PHYSICAL_GATE_ORDER")
        with (root / f"drain-{ordinal}.log").open("xb") as log:
            subprocess.run(["dotnet", "src/Jornada.Linkage.Runner/bin/Release/net10.0/Jornada.Linkage.Runner.dll",
                            "--v9-dev-incremental-queue", "drain"], stdout=log, stderr=subprocess.STDOUT,
                           check=True, timeout=3600)
        query = repeat["receipt_query"](ordinal, item["deliveryId"], item["zipSha256"], WINNER)
        http.require(http.sql_scalar(query, attempt) == "1", "PHYSICAL_GATE_PUBLICATION")
        http.sql_rows("EXEC identidade.sp_conferir_vinculo_vigente;", attempt)
        rows = repeat["snapshot"](attempt, diagnostic=True, p3_proof=True)
        repeat["publication_proof"](rows)
        http.require(observed == len(rows["versions"]) and rows["gold"] and
                     all(r["goldState"] == r["servingState"] for r in rows["gold"]), "PHYSICAL_GATE_CUT")
        reviews.append(dict(ordinal=ordinal, cpfReview=cpf_review.read_cut(
            item["deliveryId"], ordinal, lambda query: http.sql_scalar(query, attempt))))
        cuts.append(observed)
        final_rows = rows

    http.ingest(fixture, attempt, after_delivery=publish, manager_order=sorted(http.MANAGERS), receipt_dir=root)
    lineage = http.get_json(root / "http-lineage.json")
    http.require(len(cuts) == 8 and cuts[-1] == lineage["sourceVersions"] == pre["sourceVersions"] and
                 lineage["sameKeyReplayDeliveries"] == 8,
                 "PHYSICAL_GATE_LINEAGE")
    proof = verify(fixture, root, attempt, http, final_rows)
    facts = proof["checks"]["factual"]
    http.require(facts["facts"] == facts["attributed"] + facts["unattributed"] == 16 and
                 facts["attributed"] == facts["apiFacts"] > 0 and facts["truthOutsideZip"] is True,
                 "PHYSICAL_GATE_FACTS")
    receipt = dict(schema="V9_DEV_INCREMENTAL_PHYSICAL_1K_V1", sha=os.environ["JORNADA_E2E_EXACT_SHA"],
                   run=os.environ["GITHUB_RUN_ID"], attempt=os.environ["GITHUB_RUN_ATTEMPT"],
                   publishedRuns=proof["publishedRuns"], currentLinkOracleCuts=len(cuts), versionsByCut=cuts, winner=WINNER,
                   baseIdentities=1000, cpfReviewByCut=reviews, cpfReview=cpf_review.summarize(reviews),
                   corpusParity=parity["receiptSha256"],
                   identity=proof["identity"],
                   facts=facts["facts"], attributed=facts["attributed"], unattributed=facts["unattributed"])
    out = Path(os.environ["RUNNER_TEMP"]) / "v9-e2e-1k-aggregate"
    out.mkdir(mode=0o700)
    with (out / "physical-incremental.json").open("x") as target:
        json.dump(receipt, target)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as exc:
        # Private SQL and HTTP input may occur in exception messages.
        import re
        code = str(exc) if isinstance(exc, ValueError) and re.fullmatch("[A-Z][A-Z0-9_]{2,80}", str(exc)) else type(exc).__name__
        raise SystemExit("PHYSICAL_INCREMENTAL_1K_FAILED " + code) from None
