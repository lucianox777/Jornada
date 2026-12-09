#if INCREMENTAL_RANK_PROBE
using System.Data;
using System.Text.Json;
using System.Text.Json.Serialization;
using Jornada.Contracts;
using Jornada.Linkage.Parameters.Worker;
using Jornada.Linkage.Runner;
using Jornada.Operational.Sql;
using Microsoft.Data.SqlClient;

namespace Jornada.Tests.Integration;

internal sealed class Lower38PanelCapture : IAsyncDisposable
{
    private sealed record Query(Guid Token, string Manager, int Cut, string? Name, string? Mother, DateOnly? Birth, bool HasCpf);
    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web)
    {
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
        RespectRequiredConstructorParameters = true
    };
    private readonly SqlConnection db;
    private readonly SqlTransaction tx;
    private readonly V9OperationalPinnedCohortRuntime runtime;
    private readonly Guid attempt;
    private readonly Guid run;
    private readonly Lower38FrozenPanelRead.Input[] context;

    private Lower38PanelCapture(SqlConnection db, SqlTransaction tx, V9OperationalPinnedCohortRuntime runtime,
        Guid attempt, Guid run, Lower38FrozenPanelRead.Input[] context) =>
        (this.db, this.tx, this.runtime, this.attempt, this.run, this.context) = (db, tx, runtime, attempt, run, context);

    // Called while the real scorer holds the queue head before grouping/publication.
    // Pin the SQL snapshot before letting the real Runner proceed; do lengthy panel
    // work afterwards, without extending its lease or changing the database.
    internal static async Task<Lower38PanelCapture> OpenAsync(OperationalSqlAdapter sql,
        V9OperationalPinnedCohortRuntime runtime, Guid attempt)
    {
        await using var readerConnection = await sql.OpenAsync(default);
        await V9DisposableAttemptDatabase.VerifyAsync(readerConnection, attempt, default);
        using var query = new SqlCommand("""
            SELECT linkage_run_id FROM identidade.linkage_run WHERE status=N'EXECUTANDO';
            SELECT p.pessoa_observacao_id,p.cpf,p.cpf_ausente_motivo,p.nome_completo,p.data_nascimento,p.nome_mae
            FROM identidade.linkage_run_item i JOIN identidade.linkage_run r ON r.linkage_run_id=i.linkage_run_id
            JOIN silver.pessoa_observacao p ON p.pessoa_observacao_id=i.pessoa_observacao_id
            WHERE r.status=N'EXECUTANDO' ORDER BY p.pessoa_observacao_id;
            """, readerConnection);
        Guid run;
        var rows = new List<V9FrozenRunObservation>();
        await using (var r = await query.ExecuteReaderAsync())
        {
            if (!await r.ReadAsync()) throw new InvalidDataException("LOWER38_PANEL_RUN");
            run = r.GetGuid(0);
            if (await r.ReadAsync() || !await r.NextResultAsync()) throw new InvalidDataException("LOWER38_PANEL_RUN");
            while (await r.ReadAsync())
                rows.Add(new(r.GetInt64(0), new IdentityObservation(r.IsDBNull(1) ? null : r.GetString(1),
                    r.IsDBNull(2) ? null : r.GetString(2), r.IsDBNull(3) ? null : r.GetString(3),
                    r.IsDBNull(4) ? null : DateOnly.FromDateTime(r.GetDateTime(4)), r.IsDBNull(5) ? null : r.GetString(5))));
        }
        var verified = await V9ControlledDevOperationalCandidateSource.ReadAsync(readerConnection, runtime, attempt,
            run, rows, 100_000, default, true, "Development");
        var prior = verified.ExistingResolvedGoldLinksByObservation ?? throw new InvalidDataException("LOWER38_PANEL_PRIOR");
        var context = rows.Select(row => new Lower38FrozenPanelRead.Input(0,
            verified.ManagerByObservation[row.PessoaObservacaoId], verified.AuthenticatedSilverByObservation[row.PessoaObservacaoId],
            prior.TryGetValue(row.PessoaObservacaoId, out var uuid) ? uuid : null,
            verified.CpfReviewObservations.Contains(row.PessoaObservacaoId))).ToArray();
        var db = await sql.OpenAsync(default);
        try
        {
            await V9DisposableAttemptDatabase.VerifyAsync(db, attempt, default);
            await V9ControlledDevSilverGraph.PrepareTempTableAsync(db, default);
            var tx = (SqlTransaction)await db.BeginTransactionAsync(IsolationLevel.Snapshot);
            // First user-table read establishes the actual epoch of this SNAPSHOT.
            await using var check = new SqlCommand("""
                SELECT COUNT_BIG(*) FROM identidade.linkage_run WHERE linkage_run_id=@run
                AND status=N'EXECUTANDO' AND modelo_id=@model AND tipo_run='INCREMENTAL' AND registros_elegiveis=@n;
                """, db, tx);
            check.Parameters.Add("@run", SqlDbType.UniqueIdentifier).Value = run;
            check.Parameters.Add("@model", SqlDbType.UniqueIdentifier).Value = runtime.ModelId;
            check.Parameters.Add("@n", SqlDbType.BigInt).Value = rows.Count;
            if ((long)(await check.ExecuteScalarAsync())! != 1) throw new InvalidDataException("LOWER38_PANEL_EPOCH");
            return new(db, tx, runtime, attempt, run, context);
        }
        catch
        {
            await db.DisposeAsync();
            throw;
        }
    }

    internal async Task FinishAsync(DirectoryInfo root, Guid publishedRun)
    {
        if (publishedRun != run) throw new InvalidDataException("LOWER38_PANEL_WRONG_RUN");
        var file = new FileInfo(Path.Combine(root.FullName, "lower38-inputs.json"));
        if (!file.Exists || file.LinkTarget != null || file.Length is <= 0 or > 32 * 1024 * 1024)
            throw new InvalidDataException("LOWER38_PANEL_INPUT");
        var sealedBytes = await File.ReadAllBytesAsync(file.FullName);
        var inputSha256 = Convert.ToHexStringLower(System.Security.Cryptography.SHA256.HashData(sealedBytes));
        var queries = JsonSerializer.Deserialize<Query[]>(sealedBytes, Json)
            ?? throw new InvalidDataException("LOWER38_PANEL_INPUT");
        if (queries.Length == 0 || queries.Select(q => q.Token).Distinct().Count() != queries.Length ||
            queries.Any(q => q.Token == Guid.Empty || q.Cut != 10 || q.Manager is not ("SMS" or "SMDET" or "SMADS" or "SEHAB")))
            throw new InvalidDataException("LOWER38_PANEL_QUERY");
        var eligible = queries.Where(q => !q.HasCpf).ToArray();
        var inputs = context.Concat(eligible.Select((q, i) => new Lower38FrozenPanelRead.Input(i + 1, q.Manager,
            new(null, "NAO_INFORMADO_ORIGEM", q.Name, q.Birth, q.Mother), null, false))).ToArray();
        if (!long.TryParse(Environment.GetEnvironmentVariable("JORNADA_LOWER38_WORK_UNTIL"), out var end))
            throw new InvalidDataException("LOWER38_PANEL_COST_WINDOW");
        var deadline = DateTimeOffset.FromUnixTimeSeconds(end);
        var remaining = deadline - DateTimeOffset.UtcNow;
        if (remaining <= TimeSpan.Zero || remaining > TimeSpan.FromMinutes(330))
            throw new InvalidDataException("LOWER38_PANEL_COST_WINDOW");
        using var cancel = new CancellationTokenSource(remaining);
        var checkpoint = Path.Combine(root.FullName, "lower38-work.json");
        void Report(Lower38FrozenPanelRead.WorkEstimate estimate)
        {
            File.WriteAllBytes(checkpoint + ".tmp", JsonSerializer.SerializeToUtf8Bytes(estimate, Json));
            File.Move(checkpoint + ".tmp", checkpoint, overwrite: true);
        }
        var outputs = await Lower38FrozenPanelRead.ReadAsync(db, tx, runtime, attempt, inputs, deadline, Report, cancel.Token);
        if (outputs.Rows.Length != eligible.Length) throw new InvalidDataException("LOWER38_PANEL_INCOMPLETE");
        var records = outputs.Rows.Select(row => new { token = eligible[row.Position - context.Length - 1].Token,
            status = row.Decision.Status.ToString(), reason = row.Decision.Motivo,
            best = row.Decision.MelhorCandidatoUuid, score = row.Decision.MelhorScore,
            second = row.Decision.SegundoCandidatoUuid, secondScore = row.Decision.SegundoScore,
            margin = row.Decision.Margem, resolved = row.Decision.PessoaUuidResolvido,
            frameSha256 = row.Candidates.CanonicalUuidsSha256, count = row.Candidates.CandidateCount,
            row.PassAvailable, row.EvidenceSha256 });
        await using var output = new FileStream(Path.Combine(root.FullName, "lower38-results.json"), FileMode.CreateNew);
        await JsonSerializer.SerializeAsync(output, new { run, inputSha256, winner = runtime.WinnerSha256,
            context = context.Length, outputs.Cost, decisions = records }, Json);
    }

    public async ValueTask DisposeAsync()
    {
        try { await tx.DisposeAsync(); }
        finally { await db.DisposeAsync(); }
    }
}
#endif
