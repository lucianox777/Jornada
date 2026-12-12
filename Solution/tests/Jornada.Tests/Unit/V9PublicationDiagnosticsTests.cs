using Jornada.Linkage.Runner;
using Microsoft.Data.SqlClient;
using NUnit.Framework;

namespace Jornada.Tests.Unit;

[TestFixture]
public sealed class V9PublicationDiagnosticsTests
{
    private const string Sql = """
        DECLARE @lock_result INT;
        DECLARE @status NVARCHAR(30), @count bigint;
        DECLARE @run_modelo_id UNIQUEIDENTIFIER, @other int;
        IF @reavaliar_cpf=1 EXEC identidade.sp_publicar_reavaliacao_cpf @run_id;
        EXEC identidade.sp_publicar_resolucao_progressiva_linkage_lote @run_id;
        EXEC qualidade.sp_registrar_conflitos_linkage_publicados @run_id;
        EXEC identidade.sp_registrar_transicoes_linkage_run @run_id;
        UPDATE identidade.linkage_run
        SET status='PUBLICADO' WHERE linkage_run_id=@run_id;
        """;

    [Test]
    public void Disabled_observer_preserves_the_original_sql_bytes_and_sql_error_handling()
    {
        Assert.That(ReferenceEquals(Sql,V9PublicationDiagnostics.Instrument(Sql,false)),Is.True);
        using var connection = new SqlConnection();
        using var listener = V9PublicationDiagnostics.Listen(connection,null);
        Assert.That(connection.FireInfoMessageEventOnUserErrors,Is.False);
    }

    [Test]
    public void Markers_can_be_removed_to_recover_every_original_statement_exactly()
    {
        var instrumented = V9PublicationDiagnostics.Instrument(Sql,true);
        var ordinary = System.Text.RegularExpressions.Regex.Replace(instrumented,
            @"SET @jornada_trace_us=DATEDIFF_BIG\(MICROSECOND,@jornada_trace_start,SYSUTCDATETIME\(\)\);\nRAISERROR\(N'JORNADA_DIAGNOSTIC\|publish-[a-z-]+\|%I64d',0,1,@jornada_trace_us\) WITH NOWAIT;\n", "");
        ordinary=ordinary.Replace("DECLARE @jornada_trace_start datetime2(7)=SYSUTCDATETIME(), @jornada_trace_us bigint;\n", "",StringComparison.Ordinal).TrimEnd('\n');
        Assert.That(ordinary,Is.EqualTo(Sql));
        Assert.That(instrumented.Split("WITH NOWAIT;").Length-1,Is.EqualTo(9));
    }

    [Test]
    public void Unknown_messages_and_private_suffixes_never_become_phase_codes()
    {
        Assert.That(V9PublicationDiagnostics.Phase("JORNADA_DIAGNOSTIC|publish-lock"),Is.EqualTo("publish-lock"));
        Assert.That(V9PublicationDiagnostics.Phase("JORNADA_DIAGNOSTIC|publish-lock private data"),Is.Null);
        Assert.That(V9PublicationDiagnostics.Phase("private SQL or credential"),Is.Null);
        Assert.That(V9PublicationDiagnostics.ServerPhase("JORNADA_DIAGNOSTIC|publish-lock|123",out var phase,out var us),Is.True);
        Assert.That((phase,us),Is.EqualTo(("publish-lock",123L)));
        Assert.That(V9PublicationDiagnostics.ServerPhase("JORNADA_DIAGNOSTIC|publish-lock|private",out _,out _),Is.False);
    }

    [Test]
    public void Failed_batches_keep_only_closed_informational_markers_without_duplicates_or_error_conversion()
    {
        using var connection = new SqlConnection();
        var messages = new List<string>();
        using var listener = V9PublicationDiagnostics.Listen(connection,messages.Add);
        listener.ObserveMessage(16,"JORNADA_DIAGNOSTIC|publish-lock|123");
        listener.ObserveMessage(0,"private SQL or parameters");
        listener.ObserveMessage(0,"JORNADA_DIAGNOSTIC|publish-lock|123");
        listener.ObserveMessage(0,"JORNADA_DIAGNOSTIC|publish-lock|123");
        Assert.That(messages,Is.EqualTo(new[]{"sql-trace|publish-lock|123"}));
        Assert.That(connection.FireInfoMessageEventOnUserErrors,Is.False);
    }

    [Test]
    public void Changed_or_duplicated_sql_shape_is_rejected_before_execution()
    {
        foreach(var changed in new[]{Sql.Replace("DECLARE @lock_result INT;",""),Sql+Sql})
            Assert.That((Func<string>)(()=>V9PublicationDiagnostics.Instrument(changed,true)),
                Throws.TypeOf<InvalidDataException>().With.Message.EqualTo("RUNNER_V9_DIAGNOSTIC_SQL_SHAPE"));
    }
}
