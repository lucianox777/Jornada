using Microsoft.Data.SqlClient;

namespace Jornada.Linkage.Runner;

// Constant informational markers only, installed by the controlled DEV observer.
// Severity zero never converts SQL user errors into informational events.
internal static class V9PublicationDiagnostics
{
    private const string Prefix = "JORNADA_DIAGNOSTIC|";
    private static readonly string[] Phases = ["publish-lock","publish-counts","publish-integrity",
        "publish-cpf-review","publish-threshold-proposal","publish-progressive","publish-conflicts",
        "publish-transitions","publish-run-update","publish-sql-end"];

    private static string Marker(string phase) =>
        "SET @jornada_trace_us=DATEDIFF_BIG(MICROSECOND,@jornada_trace_start,SYSUTCDATETIME());\n" +
        $"RAISERROR(N'{Prefix}{phase}|%I64d',0,1,@jornada_trace_us) WITH NOWAIT;\n";

    internal static string Instrument(string sql, bool enabled)
    {
        if (!enabled) return sql;
        static string Before(string text, string anchor, string phase)
        {
            var position=text.IndexOf(anchor,StringComparison.Ordinal);
            if (position<0 || position!=text.LastIndexOf(anchor,StringComparison.Ordinal))
                throw new InvalidDataException("RUNNER_V9_DIAGNOSTIC_SQL_SHAPE");
            return text.Insert(position,Marker(phase));
        }
        sql=Before(sql,"DECLARE @lock_result INT;","publish-lock");
        sql=Before(sql,"DECLARE @status NVARCHAR(30)","publish-counts");
        sql=Before(sql,"DECLARE @run_modelo_id UNIQUEIDENTIFIER,","publish-integrity");
        sql=Before(sql,"IF @reavaliar_cpf=1 EXEC identidade.sp_publicar_reavaliacao_cpf","publish-cpf-review");
        var stockPublisher = sql.Contains("EXEC runner_dev.publish_stock2097",StringComparison.Ordinal);
        var thresholdPublisher = sql.Contains("EXEC runner_dev.publish_thresholds",StringComparison.Ordinal);
        if (stockPublisher && thresholdPublisher) throw new InvalidDataException("RUNNER_V9_DIAGNOSTIC_SQL_SHAPE");
        if (stockPublisher || thresholdPublisher)
        {
            sql=Before(sql,"DECLARE @model uniqueidentifier=@modelo_cpf","publish-threshold-proposal");
            sql=Before(sql,stockPublisher ? "EXEC runner_dev.publish_stock2097" : "EXEC runner_dev.publish_thresholds","publish-progressive");
        }
        else sql=Before(sql,"EXEC identidade.sp_publicar_resolucao_progressiva_linkage_lote","publish-progressive");
        sql=Before(sql,"EXEC qualidade.sp_registrar_conflitos_linkage_publicados","publish-conflicts");
        sql=Before(sql,"EXEC identidade.sp_registrar_transicoes_linkage_run","publish-transitions");
        sql=Before(sql,"UPDATE identidade.linkage_run\nSET status='PUBLICADO'","publish-run-update");
        // No marker is inserted between an existing statement and its @@ROWCOUNT
        // guard. The caller ignores ExecuteNonQuery's row count and the following
        // RPC starts its own statements; original business SQL remains verbatim.
        return "DECLARE @jornada_trace_start datetime2(7)=SYSUTCDATETIME(), @jornada_trace_us bigint;\n" +
            sql + "\n" + Marker("publish-sql-end");
    }

    internal static string? Phase(string message)
    {
        foreach (var phase in Phases)
            if (message==Prefix+phase) return phase;
        return null;
    }

    internal static bool ServerPhase(string message,out string phase,out long elapsedUs)
    {
        phase="";elapsedUs=0;
        var separator=message.LastIndexOf('|');
        if (separator<0 || Phase(message[..separator]) is not string known
            || !long.TryParse(message.AsSpan(separator+1),System.Globalization.NumberStyles.AllowLeadingSign,
                System.Globalization.CultureInfo.InvariantCulture,out elapsedUs)) return false;
        phase=known;
        return true;
    }

    internal static Subscription Listen(SqlConnection connection, Action<string>? observer) => new(connection,observer);

    internal sealed class Subscription : IDisposable
    {
        private readonly SqlConnection connection;
        private readonly Action<string>? observer;
        private readonly HashSet<(string Phase,long Elapsed)> seen = [];
        private readonly object gate = new();

        internal Subscription(SqlConnection connection,Action<string>? observer)
        {
            this.connection=connection;
            this.observer=observer;
            if (observer is not null) connection.InfoMessage+=Message;
        }
        private void Message(object sender,SqlInfoMessageEventArgs args)
        {
            foreach (SqlError error in args.Errors) ObserveMessage(error.Class,error.Message);
        }
        internal void ObserveError(SqlException exception)
        {
            // SqlClient can retain informational messages in Errors when a later
            // statement fails. Keep severity-0 markers; rethrow the SQL error.
            if (observer is null) return;
            foreach (SqlError error in exception.Errors) ObserveMessage(error.Class,error.Message);
        }
        internal void ObserveMessage(byte severity,string message)
        {
            try
            {
                if (observer is null || severity!=0 || !ServerPhase(message,out var phase,out var elapsed)) return;
                lock(gate)
                {
                    if (!seen.Add((phase,elapsed))) return;
                    observer("sql-trace|"+phase+"|"+elapsed.ToString(System.Globalization.CultureInfo.InvariantCulture));
                }
            }
            catch { /* Diagnostics cannot change SQL publication. */ }
        }
        public void Dispose()
        {
            if (observer is not null) connection.InfoMessage-=Message;
        }
    }
}
