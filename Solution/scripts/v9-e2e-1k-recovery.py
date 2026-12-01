"""Exercise an internal transaction failure only in the isolated synthetic FULL fixture."""
from concurrent.futures import ThreadPoolExecutor
import time
import uuid


def install_fault(sql):
    # Caller has reserved the SQL instance, verified the resident attempt, and checked for empty Silver.
    sql("EXEC(N'CREATE TRIGGER silver.e2e_poison_on_insert ON silver.pessoa_observacao "
        "AFTER INSERT AS THROW 52996,''E2E_INTERNAL_FAILURE'',1;'); SELECT 1;")


def recover(sql, delivery, sha):
    receipt = str(uuid.UUID(delivery))
    def check(ok, condition):
        if not ok:
            raise ValueError(condition)

    for _ in range(120):
        if sql(f"SELECT COUNT(*) FROM ingestao.lote WHERE entrega_id='{receipt}' AND status='POISON';") == "1":
            break
        time.sleep(1)
    else:
        raise ValueError("RECOVERY_POISON_TIMEOUT")
    state = sql(f"SELECT CONCAT(lote_id,'|',tentativa_count) FROM ingestao.lote WHERE entrega_id='{receipt}';")
    lot, count = state.split("|")
    lot = str(uuid.UUID(lot))
    attempt = int(count)
    check(attempt >= 2, "RECOVERY_RETRY_NOT_OBSERVED")
    check(sql(f"SELECT COUNT(*) FROM silver.pessoa_observacao WHERE lote_id='{lot}';") == "0",
          "RECOVERY_SILVER_NOT_ROLLED_BACK")
    check(sql(f"SELECT COUNT(*) FROM ingestao.item_processado WHERE lote_id='{lot}';") == "0",
          "RECOVERY_ITEMS_NOT_ROLLED_BACK")
    sql("DROP TRIGGER silver.e2e_poison_on_insert; SELECT 1;")
    procedure = "EXEC ingestao.sp_autorizar_recuperacao_poison_dev"
    args = f"'{receipt}','{lot}',{attempt},'{sha}',N'CI-DEV-causa-corrigida'"
    command = f"{procedure} {args};"
    # Reject an incorrect payload, preserving the terminal lot and its evidence.
    wrong_sha = ("0" if sha[0] != "0" else "1") + sha[1:]
    check(sql("BEGIN TRY " + command.replace(sha, wrong_sha) +
              " SELECT 0; END TRY BEGIN CATCH SELECT ERROR_NUMBER(); END CATCH;") == "52993",
          "RECOVERY_WRONG_HASH_ACCEPTED")
    for terminal in ("QUARENTENA", "REJEITADO"):
        probe = (f"BEGIN TRANSACTION; UPDATE ingestao.lote SET status='{terminal}' WHERE lote_id='{lot}'; "
                 "BEGIN TRY " + command + " ROLLBACK TRANSACTION; SELECT 0; END TRY "
                 "BEGIN CATCH DECLARE @err INT=ERROR_NUMBER(); "
                 "IF XACT_STATE()<>0 ROLLBACK TRANSACTION; SELECT @err; END CATCH;")
        check(sql(probe) == "52994", "RECOVERY_TERMINAL_STATE_ACCEPTED")
    sql("BEGIN TRANSACTION; " + command + " ROLLBACK TRANSACTION; SELECT 1;")
    check(sql(f"SELECT COUNT(*) FROM ingestao.lote_recuperacao WHERE lote_id='{lot}';") == "0",
          "RECOVERY_AUDIT_NOT_ROLLED_BACK")
    check(sql(f"SELECT COUNT(*) FROM ingestao.lote WHERE lote_id='{lot}' AND status='POISON';") == "1",
          "RECOVERY_STATE_NOT_ROLLED_BACK")
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(sql, [command + " SELECT 1;"] * 2))
    check(results == ["1", "1"], "RECOVERY_CONCURRENT_CALL_FAILED")
    check(sql(f"SELECT COUNT(*) FROM ingestao.lote_recuperacao WHERE lote_id='{lot}' "
              f"AND entrega_id='{receipt}' AND tentativa_count={attempt} AND payload_sha256='{sha}';") == "1",
          "RECOVERY_AUDIT_DIVERGENCE")
    return attempt
