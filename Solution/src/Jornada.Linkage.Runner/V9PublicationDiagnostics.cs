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
        if (sql.Contains("EXEC runner_dev.publish_thresholds",StringComparison.Ordinal))
        {
            sql=Before(sql,"DECLARE @model uniqueidentifier=@modelo_cpf","publish-threshold-proposal");
            sql=Before(sql,"EXEC runner_dev.publish_thresholds","publish-progressive");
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

    internal static IDisposable Listen(SqlConnection connection, Action<string>? observer)
    {
        if (observer is null) return new Subscription(()=>{});
        void Message(object sender, SqlInfoMessageEventArgs args)
        {
            foreach (SqlError error in args.Errors)
                if (ServerPhase(error.Message,out var phase,out var elapsed))
                    try { observer("sql-trace|"+phase+"|"+elapsed.ToString(System.Globalization.CultureInfo.InvariantCulture)); }
                    catch { /* Diagnostics cannot change SQL publication. */ }
        }
        SqlInfoMessageEventHandler handler=Message;
        connection.InfoMessage+=handler;
        return new Subscription(()=>connection.InfoMessage-=handler);
    }
    private sealed class Subscription(Action dispose) : IDisposable
    {
        public void Dispose()=>dispose();
    }
}
