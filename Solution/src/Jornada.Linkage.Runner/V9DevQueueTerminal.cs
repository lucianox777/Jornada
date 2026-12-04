using System.Data;
using Jornada.Operational.Sql;
using Microsoft.Data.SqlClient;

namespace Jornada.Linkage.Runner;

internal static class V9DevQueueTerminal
{
    // SQL change tracking covers inserts, updates and deletes in the committing
    // transaction, including bulk writes. The previous receipt supplies its commit
    // version, so the previous package's own Gold/index publication is excluded.
    private const string ProtectedTables = """
        SELECT t.object_id,QUOTENAME(SCHEMA_NAME(t.schema_id))+'.'+QUOTENAME(t.name) AS tabela
        FROM sys.tables t
        WHERE SCHEMA_NAME(t.schema_id) IN ('silver','gold')
           OR t.object_id IN (OBJECT_ID(N'identidade.blocking_chave_v9'),OBJECT_ID(N'identidade.blocking_chave_v9_cobertura'))
        """;

    internal static async Task EnableTrackingAsync(SqlConnection db, Guid attempt, CancellationToken ct)
    {
        await V9DisposableAttemptDatabase.VerifyAsync(db, attempt, ct);
        await using var cmd = new SqlCommand("""
            IF NOT EXISTS(SELECT 1 FROM sys.change_tracking_databases WHERE database_id=DB_ID())
            BEGIN
                IF EXISTS(SELECT 1 FROM ingestao.entrega) THROW 52968,'V9_QUEUE_REQUIRES_FRESH_GUARDS',1;
                ALTER DATABASE CURRENT SET CHANGE_TRACKING = ON (CHANGE_RETENTION = 7 DAYS, AUTO_CLEANUP = OFF);
            END;
            """, db);
        await cmd.ExecuteNonQueryAsync(ct);
    }

    internal static async Task InstallGuardsAsync(SqlConnection db, SqlTransaction tx, CancellationToken ct)
    {
        await using var command = new SqlCommand($"""
            IF OBJECT_ID(N'ingestao.tr_v9_fila_recuperacao') IS NULL
            BEGIN
                IF EXISTS(SELECT 1 FROM ingestao.v9_fila_entrega)
                    THROW 52968,'V9_QUEUE_REQUIRES_FRESH_GUARDS',1;
                CREATE TABLE ingestao.v9_fila_limite(ordinal bigint PRIMARY KEY);
                ALTER TABLE ingestao.v9_fila_limite ENABLE CHANGE_TRACKING;
                DECLARE @table nvarchar(517),@ddl nvarchar(max);
                DECLARE tables_cursor CURSOR LOCAL FAST_FORWARD FOR
                    SELECT tabela FROM ({ProtectedTables}) t
                    WHERE NOT EXISTS(SELECT 1 FROM sys.change_tracking_tables ct WHERE ct.object_id=t.object_id);
                OPEN tables_cursor;
                FETCH NEXT FROM tables_cursor INTO @table;
                WHILE @@FETCH_STATUS=0
                BEGIN
                    SET @ddl=N'ALTER TABLE '+@table+N' ENABLE CHANGE_TRACKING';
                    EXEC(@ddl);
                    FETCH NEXT FROM tables_cursor INTO @table;
                END;
                CLOSE tables_cursor;
                DEALLOCATE tables_cursor;
                INSERT ingestao.v9_fila_limite VALUES(0);

                -- The governed procedure inserts the authorization before releasing its
                -- lot. D8 replays only read ingestion receipts and never enter this path.
                EXEC(N'CREATE TRIGGER ingestao.tr_v9_fila_recuperacao ON ingestao.lote_recuperacao AFTER INSERT AS
                BEGIN
                    SET NOCOUNT ON;
                    DECLARE @start bigint;
                    SELECT @start=admitido FROM ingestao.v9_fila_cursor WITH(UPDLOCK,HOLDLOCK) WHERE singleton=1;
                    IF EXISTS(SELECT 1 FROM inserted i WHERE NOT EXISTS(
                        SELECT 1 FROM ingestao.v9_fila_entrega q WHERE q.entrega_id=i.entrega_id
                        AND q.estado_terminal=''QUARENTENA'' AND q.pacote_sha256=i.payload_sha256 COLLATE Latin1_General_100_BIN2
                        AND NOT EXISTS(SELECT 1 FROM ingestao.v9_fila_entrega n WHERE n.entrega_id=q.entrega_id
                            AND n.estado_terminal IS NOT NULL AND n.ordinal>q.ordinal)
                        AND EXISTS(SELECT 1 FROM OPENJSON(q.lotes_terminais) WITH(
                            lote_id uniqueidentifier, tentativa_count int, status nvarchar(30)) l
                            WHERE l.lote_id=i.lote_id AND l.tentativa_count=i.tentativa_count AND l.status=''POISON'')))
                        THROW 52968,''V9_QUEUE_QUARANTINE_RECEIPT_REQUIRED'',1;
                    ;WITH chegadas AS (
                        SELECT i.entrega_id, MIN(i.autorizado_em) AS recebido_em,
                               MAX(q.ordinal) AS ordinal_terminal
                        FROM inserted i JOIN ingestao.v9_fila_entrega q ON q.entrega_id=i.entrega_id
                        WHERE q.estado_terminal=''QUARENTENA'' AND NOT EXISTS(
                            SELECT 1 FROM ingestao.v9_fila_entrega q WHERE q.entrega_id=i.entrega_id AND q.estado_terminal IS NULL) GROUP BY i.entrega_id)
                    INSERT ingestao.v9_fila_entrega(ordinal,entrega_id,recebido_em)
                    SELECT @start+ROW_NUMBER() OVER(ORDER BY recebido_em,ordinal_terminal),entrega_id,recebido_em FROM chegadas;
                    DECLARE @novas int=@@ROWCOUNT;
                    UPDATE ingestao.v9_fila_cursor SET admitido=admitido+@novas WHERE singleton=1;
                END');
            END;
            """, db, tx);
        await command.ExecuteNonQueryAsync(ct);
    }

    internal static async Task CloseAsync(SqlConnection db, Guid delivery, CancellationToken ct)
    {
        await using var tx = (SqlTransaction)await db.BeginTransactionAsync(IsolationLevel.Serializable, ct);
        await using var command = new SqlCommand($"""
            DECLARE @ordinal bigint;
            SELECT @ordinal=concluido+1 FROM ingestao.v9_fila_cursor WITH(UPDLOCK,HOLDLOCK) WHERE singleton=1;
            IF EXISTS(SELECT 1 FROM ingestao.v9_fila_entrega WHERE ordinal=@ordinal AND entrega_id=@delivery)
            BEGIN
                DECLARE @previous bigint=@ordinal-1,@cut bigint,@table nvarchar(517),@sql nvarchar(max);
                SELECT @cut=SYS_CHANGE_VERSION FROM CHANGETABLE(VERSION ingestao.v9_fila_limite,(ordinal),(@previous)) v;
                IF @cut IS NULL OR EXISTS(SELECT 1 FROM ({ProtectedTables}) t
                    WHERE CHANGE_TRACKING_MIN_VALID_VERSION(t.object_id) IS NULL OR CHANGE_TRACKING_MIN_VALID_VERSION(t.object_id)>@cut)
                    THROW 52968,'V9_QUEUE_EFFECT_PROOF_MISSING',1;
                DECLARE changes_cursor CURSOR LOCAL FAST_FORWARD FOR SELECT tabela FROM ({ProtectedTables}) t;
                OPEN changes_cursor;
                FETCH NEXT FROM changes_cursor INTO @table;
                WHILE @@FETCH_STATUS=0
                BEGIN
                    SET @sql=N'IF EXISTS(SELECT 1 FROM CHANGETABLE(CHANGES '+@table+N',@cut) c)
                        THROW 52968,''V9_QUEUE_TERMINAL_EFFECT_PROOF_REQUIRED'',1;';
                    EXEC sys.sp_executesql @sql,N'@cut bigint',@cut;
                    FETCH NEXT FROM changes_cursor INTO @table;
                END;
                CLOSE changes_cursor;
                DEALLOCATE changes_cursor;
                UPDATE q SET estado_terminal=e.status,pacote_sha256=e.payload_sha256,encerrado_em=SYSDATETIMEOFFSET(),
                    lotes_terminais=(SELECT l.lote_id,l.lote_seq,l.status,l.erro_codigo,l.tentativa_count
                        FROM ingestao.lote l WHERE l.entrega_id=e.entrega_id ORDER BY l.lote_seq FOR JSON PATH)
                FROM ingestao.v9_fila_entrega q JOIN ingestao.entrega e ON e.entrega_id=q.entrega_id
                WHERE q.ordinal=@ordinal AND q.run_id IS NULL AND q.estado_terminal IS NULL
                  AND e.status IN ('REJEITADA','QUARENTENA')
                  AND NOT EXISTS(SELECT 1 FROM identidade.linkage_run r WHERE r.correlation_id=e.entrega_id)
                  AND EXISTS(SELECT 1 FROM bronze.entrega_arquivo b WHERE b.entrega_id=e.entrega_id AND b.payload_sha256=e.payload_sha256)
                  AND EXISTS(SELECT 1 FROM ingestao.lote l WHERE l.entrega_id=e.entrega_id GROUP BY l.entrega_id
                      HAVING COUNT_BIG(*)=MAX(lote_total) AND MIN(lote_total)=MAX(lote_total) AND MIN(lote_seq)=1 AND MAX(lote_seq)=MAX(lote_total)
                      AND SUM(CASE WHEN status IN ('REJEITADO','QUARENTENA','POISON') AND erro_codigo IS NOT NULL THEN 1 ELSE 0 END)>0)
                  AND NOT EXISTS(SELECT 1 FROM ingestao.lote l WHERE l.entrega_id=e.entrega_id AND
                      (l.lease_id IS NOT NULL OR l.status NOT IN ('REJEITADO','QUARENTENA','POISON','PENDENTE')
                       OR EXISTS(SELECT 1 FROM ingestao.item_processado i WHERE i.lote_id=l.lote_id)
                       OR EXISTS(SELECT 1 FROM silver.pessoa_observacao p WHERE p.lote_id=l.lote_id)
                       OR EXISTS(SELECT 1 FROM silver.registro_observacao f WHERE f.lote_id=l.lote_id)));
                IF @@ROWCOUNT<>1 THROW 52968,'V9_QUEUE_TERMINAL_EFFECT_PROOF_REQUIRED',1;
                INSERT ingestao.v9_fila_limite VALUES(@ordinal);
                UPDATE ingestao.v9_fila_cursor SET concluido=@ordinal WHERE singleton=1 AND concluido=@ordinal-1;
                IF @@ROWCOUNT<>1 THROW 52962,'V9_QUEUE_CURSOR_MISSING',1;
            END;
            """, db, tx);
        command.Parameters.Add("@delivery", SqlDbType.UniqueIdentifier).Value = delivery;
        await command.ExecuteNonQueryAsync(ct);
        await tx.CommitAsync(ct);
    }
}
