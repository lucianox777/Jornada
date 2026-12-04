using System.Data;
using Jornada.Operational.Sql;
using Microsoft.Data.SqlClient;

namespace Jornada.Linkage.Runner;

// Installed only in an authenticated, empty disposable attempt. Admission, receipt and
// cursor changes participate in the transactions that create the delivery and publish Gold.
internal static class V9DevDeliveryQueue
{
    internal static async Task InstallAsync(SqlConnection db, Guid attempt, CancellationToken ct)
    {
        await V9DevQueueTerminal.EnableTrackingAsync(db, attempt, ct);
        await using var tx = (SqlTransaction)await db.BeginTransactionAsync(IsolationLevel.Serializable, ct);
        await V9DisposableAttemptDatabase.VerifyAsync(db, attempt, ct, tx);
        await using var init = new SqlCommand("""
            DECLARE @lock int;
            EXEC @lock=sys.sp_getapplock @Resource='Jornada.V9.QueueInstall',@LockMode='Exclusive',@LockOwner='Transaction';
            IF @lock<0 THROW 52960,'V9_QUEUE_INSTALL_LOCK',1;
            IF OBJECT_ID('ingestao.v9_fila_cursor','U') IS NULL
            BEGIN
                IF EXISTS(SELECT 1 FROM ingestao.entrega WITH(TABLOCKX,HOLDLOCK))
                  OR EXISTS(SELECT 1 FROM silver.pessoa_observacao)
                  OR EXISTS(SELECT 1 FROM identidade.linkage_run)
                  OR EXISTS(SELECT 1 FROM gold.pessoa)
                  THROW 52961,'V9_QUEUE_REQUIRES_EMPTY_ATTEMPT',1;
                CREATE TABLE ingestao.v9_fila_cursor(
                    singleton tinyint PRIMARY KEY CHECK(singleton=1), admitido bigint NOT NULL,
                    concluido bigint NOT NULL, CHECK(concluido>=0 AND concluido<=admitido));
                INSERT ingestao.v9_fila_cursor VALUES(1,0,0);
                CREATE TABLE ingestao.v9_fila_entrega(
                    ordinal bigint PRIMARY KEY, recebido_em datetimeoffset(7) NOT NULL, entrega_id uniqueidentifier NOT NULL REFERENCES ingestao.entrega,
                    estado_terminal varchar(12) NULL, encerrado_em datetimeoffset NULL, lotes_terminais nvarchar(max) NULL,
                    run_id uniqueidentifier NULL REFERENCES identidade.linkage_run,
                    pacote_sha256 char(64) COLLATE Latin1_General_100_BIN2 NULL, indice_sha256 char(64) COLLATE Latin1_General_100_BIN2 NULL, publicado_em datetimeoffset NULL,
                    CHECK ((run_id IS NULL AND estado_terminal IS NULL AND encerrado_em IS NULL AND lotes_terminais IS NULL AND pacote_sha256 IS NULL AND indice_sha256 IS NULL AND publicado_em IS NULL)
                        OR (run_id IS NULL AND estado_terminal IS NOT NULL AND lotes_terminais IS NOT NULL AND estado_terminal IN ('REJEITADA','QUARENTENA') AND encerrado_em IS NOT NULL
                            AND pacote_sha256 IS NOT NULL AND indice_sha256 IS NULL AND publicado_em IS NULL)
                        OR (run_id IS NOT NULL AND estado_terminal IS NULL AND encerrado_em IS NULL AND lotes_terminais IS NULL AND pacote_sha256 IS NOT NULL AND indice_sha256 IS NOT NULL AND publicado_em IS NOT NULL)));
                CREATE UNIQUE INDEX ux_v9_fila_entrega_aberta ON ingestao.v9_fila_entrega(entrega_id) WHERE estado_terminal IS NULL;
                CREATE UNIQUE INDEX ux_v9_fila_run ON ingestao.v9_fila_entrega(run_id) WHERE run_id IS NOT NULL;
                EXEC(N'CREATE OR ALTER VIEW ingestao.v_admissao_cadastral AS
                    SELECT entrega_id,recebido_em,ordinal AS ordinal_admissao
                    FROM ingestao.v9_fila_entrega WHERE estado_terminal IS NULL');
                EXEC(N'CREATE TRIGGER ingestao.tr_v9_fila_admissao ON ingestao.entrega AFTER INSERT AS
                BEGIN
                    SET NOCOUNT ON;
                    DECLARE @n bigint=(SELECT COUNT_BIG(*) FROM inserted), @start bigint;
                    UPDATE ingestao.v9_fila_cursor SET @start=admitido,admitido=admitido+@n WHERE singleton=1;
                    IF @@ROWCOUNT<>1 THROW 52962,''V9_QUEUE_CURSOR_MISSING'',1;
                    INSERT ingestao.v9_fila_entrega(ordinal,entrega_id,recebido_em)
                    -- HTTP admits one package per transaction. A set admitted in one statement
                    -- has no inherent row order. Use immutable request fields to reserve its
                    -- ordinal range; consumers use only the assigned, durable queue ordinal.
                    SELECT @start+ROW_NUMBER() OVER(ORDER BY i.recebido_em,
                        g.codigo COLLATE Latin1_General_100_BIN2,i.payload_sha256 COLLATE Latin1_General_100_BIN2,
                        i.idempotency_key COLLATE Latin1_General_100_BIN2),i.entrega_id,i.recebido_em
                    FROM inserted i JOIN ref.gestor g ON g.gestor_id=i.gestor_id;
                END');
                EXEC(N'CREATE TRIGGER identidade.tr_v9_fila_run ON identidade.linkage_run AFTER INSERT AS
                BEGIN
                    SET NOCOUNT ON;
                    IF EXISTS(SELECT 1 FROM inserted r WHERE NOT EXISTS(
                      SELECT 1 FROM ingestao.v9_fila_cursor c JOIN ingestao.v9_fila_entrega q ON q.ordinal=c.concluido+1
                      JOIN ingestao.entrega e ON e.entrega_id=q.entrega_id
                      WHERE c.singleton=1 AND r.correlation_id=e.entrega_id AND e.status=''PROCESSADA''
                        AND r.modelo_versao=9 AND r.tipo_run=''INCREMENTAL'' AND r.solicitado_por=''V9_DEV_QUEUE''))
                      THROW 52964,''V9_QUEUE_RUN_OUTSIDE_HEAD'',1;
                END');
            END;
            IF NOT EXISTS(SELECT 1 FROM sys.triggers WHERE object_id=OBJECT_ID('ingestao.tr_v9_fila_admissao') AND is_disabled=0)
               THROW 52962,'V9_QUEUE_ADMISSION_DISABLED',1;
            """, db, tx);
        await init.ExecuteNonQueryAsync(ct);
        await V9DevQueueTerminal.InstallGuardsAsync(db, tx, ct);
        await tx.CommitAsync(ct);
    }

    internal static async Task<Guid?> HeadAsync(SqlConnection db, bool requireProcessed, CancellationToken ct, SqlTransaction? tx = null)
    {
        await using var cmd = new SqlCommand("""
            SELECT q.entrega_id FROM ingestao.v9_fila_cursor c
            JOIN ingestao.v9_fila_entrega q ON q.ordinal=c.concluido+1
            JOIN ingestao.entrega e ON e.entrega_id=q.entrega_id
            WHERE c.singleton=1 AND q.run_id IS NULL AND (@processed=0 OR
               (e.status='PROCESSADA' AND EXISTS(SELECT 1 FROM ingestao.lote WHERE entrega_id=e.entrega_id)
                AND NOT EXISTS(SELECT 1 FROM ingestao.lote WHERE entrega_id=e.entrega_id AND status<>'PROCESSADO')));
            """, db, tx);
        cmd.Parameters.Add("@processed", SqlDbType.Bit).Value = requireProcessed;
        return (Guid?)await cmd.ExecuteScalarAsync(ct);
    }

    internal static async Task ReceiptAsync(SqlConnection db, SqlTransaction tx, Guid delivery, Guid run,
        string fingerprint, CancellationToken ct)
    {
        await using var cmd = new SqlCommand("""
            UPDATE q SET run_id=r.linkage_run_id,pacote_sha256=e.payload_sha256,indice_sha256=b.conteudo_sha256,publicado_em=r.publicado_em
            FROM ingestao.v9_fila_cursor c WITH(UPDLOCK,HOLDLOCK)
            JOIN ingestao.v9_fila_entrega q ON q.ordinal=c.concluido+1
            JOIN ingestao.entrega e ON e.entrega_id=q.entrega_id
            JOIN identidade.linkage_run r ON r.correlation_id=q.entrega_id
            CROSS JOIN identidade.blocking_chave_v9_cobertura b
            WHERE c.singleton=1 AND q.entrega_id=@delivery AND q.run_id IS NULL AND r.linkage_run_id=@run
              AND e.status='PROCESSADA' AND EXISTS(SELECT 1 FROM ingestao.lote WHERE entrega_id=e.entrega_id)
              AND NOT EXISTS(SELECT 1 FROM ingestao.lote WHERE entrega_id=e.entrega_id AND status<>'PROCESSADO')
              AND r.status='PUBLICADO' AND r.tipo_run='INCREMENTAL' AND r.modelo_versao=9
              AND r.avaliados=r.registros_elegiveis AND b.projection_fingerprint_sha256=@fingerprint
              AND b.conteudo_sha256 IS NOT NULL;
            IF @@ROWCOUNT<>1 THROW 52963,'V9_QUEUE_RECEIPT_REJECTED',1;
            INSERT ingestao.v9_fila_limite(ordinal) SELECT concluido+1 FROM ingestao.v9_fila_cursor WHERE singleton=1;
            UPDATE ingestao.v9_fila_cursor SET concluido=concluido+1 WHERE singleton=1;
            IF @@ROWCOUNT<>1 THROW 52962,'V9_QUEUE_CURSOR_MISSING',1;
            """, db, tx);
        cmd.Parameters.Add("@delivery", SqlDbType.UniqueIdentifier).Value = delivery;
        cmd.Parameters.Add("@run", SqlDbType.UniqueIdentifier).Value = run;
        cmd.Parameters.Add("@fingerprint", SqlDbType.Char,64).Value = fingerprint;
        await cmd.ExecuteNonQueryAsync(ct);
    }
}
