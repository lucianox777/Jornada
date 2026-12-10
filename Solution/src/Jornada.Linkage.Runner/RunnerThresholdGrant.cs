using System.Data;
using System.Text.Json;
using Jornada.Linkage.Core;
using Microsoft.Data.SqlClient;

namespace Jornada.Linkage.Runner;

internal sealed record RunnerThresholdGrant(Guid Id, Guid Attempt, string Configuration, string ReportBase64, V9CalibratorThresholds Parameters)
{
    internal sealed record Witness(long id, Guid candidate, decimal score, string frame, int candidates);

    internal static async Task<byte[]> ReadAsync(SqlConnection db, Guid id, Guid attempt, CancellationToken ct)
    {
        using var cmd = new SqlCommand("EXEC runner_dev.check_threshold_grant @id,@attempt,@pin", db);
        cmd.Parameters.AddWithValue("@id",id);
        cmd.Parameters.AddWithValue("@attempt",attempt);
        cmd.Parameters.AddWithValue("@pin",Convert.FromHexString(V9DevRunnerSetup.Campaign38Winner));
        return await cmd.ExecuteScalarAsync(ct) as byte[] ?? throw new InvalidOperationException("RUNNER_V9_THRESHOLD_GRANT_UNAVAILABLE");
    }

    internal static string PublicationSql(string ordinary)
    {
        const string original = "EXEC identidade.sp_publicar_resolucao_progressiva_linkage_lote";
        var index = ordinary.IndexOf(original,StringComparison.Ordinal);
        if (index < 0 || index != ordinary.LastIndexOf(original,StringComparison.Ordinal))
            throw new InvalidDataException("RUNNER_V9_THRESHOLD_PUBLICATION_CONTRACT");
        using var reader = new StreamReader(typeof(RunnerThresholdGrant).Assembly.GetManifestResourceStream("RunnerThresholdProposal.sql")!);
        return ordinary[..index] + """
            DECLARE @model uniqueidentifier=@modelo_cpf,@delivery uniqueidentifier=(SELECT correlation_id FROM identidade.linkage_run WHERE linkage_run_id=@run_id);
            """ + "\n" + reader.ReadToEnd() + "\nEXEC runner_dev.publish_thresholds @grant_id=@grant,@attempt=@attempt,@report=@report," + ordinary[(index+original.Length)..];
    }

    internal void Bind(SqlCommand cmd, List<Witness> witnesses)
    {
        cmd.Parameters.AddWithValue("@grant",Id);
        cmd.Parameters.AddWithValue("@attempt",Attempt);
        cmd.Parameters.AddWithValue("@pin",Convert.FromHexString(V9DevRunnerSetup.Campaign38Winner));
        cmd.Parameters.AddWithValue("@report",Convert.FromBase64String(ReportBase64));
        cmd.Parameters.AddWithValue("@seal",Convert.FromHexString(Configuration));
        cmd.Parameters.AddWithValue("@lower",Parameters.Lower);
        cmd.Parameters.AddWithValue("@upper",Parameters.Upper);
        cmd.Parameters.Add("@witness",SqlDbType.NVarChar,-1).Value=JsonSerializer.Serialize(witnesses);
    }
}
