using System.Diagnostics;
using System.Text.Json;
using Microsoft.Data.SqlClient;

namespace Jornada.Tests.Integration;

// A test-probe journal, never an authorization or publication mechanism.
// Each complete line survives a child failure. Only closed scalar fields exist.
internal sealed class ThresholdCutDiagnostics : IDisposable
{
    internal static readonly HashSet<string> Operations = new(StringComparer.Ordinal)
    {
        "unobserved", "model-load", "runner-prepare", "calibrator-model-load", "calibrator-replay",
        "candidate-reference-audit", "runner-post-candidate-audit", "runner-post-replay", "instrument-census",
        "runner-post-census", "full-admission", "full-lease", "full-freeze-universe", "full-read-frozen",
        "full-prepare", "full-persist-batches", "full-publication", "full-grouping", "full-gold-scoring",
        "full-translation", "read-snapshot-authentication", "read-blocking-maintenance", "read-gold-candidates",
        "read-secure-origins", "read-silver-graph", "publish-progressive-ledger", "publish-recompose-gold",
        "publish-serving", "publish-blocking", "publish-blocking-v9-maintenance", "publish-commit",
        "read-gold-plan", "read-gold-open", "read-gold-stream", "read-gold-independent",
        "read-gold-hydrate", "read-gold-membership-guard", "read-gold-remount",
        "publish-lock", "publish-counts", "publish-integrity", "publish-cpf-review",
        "publish-threshold-proposal", "publish-progressive", "publish-conflicts",
        "publish-transitions", "publish-run-update", "publish-sql-end", "publication-returned", "receipt-written"
    };
    private static readonly HashSet<string> Guards = new(StringComparer.Ordinal)
    {
        "ENGINEERING_PUBLICATION", "ENGINEERING_CENSUS", "CALIBRATOR_INDEPENDENT_PARITY",
        "RUNNER_V9_THRESHOLD_GRANT_UNAVAILABLE", "RUNNER_V9_THRESHOLD_PUBLICATION_CONTRACT",
        "RUNNER_V9_DEV_CANDIDATE_SET_MISMATCH", "RUNNER_V9_CANDIDATE_RESULT_SET_MISMATCH",
        "RUNNER_V9_DEV_GOLD_REFERENCE_MISSING", "RUNNER_V9_DEV_GOLD_REFERENCE_STALE",
        "RUNNER_V9_DEV_FROZEN_UNIVERSE_INVALID", "ENGINEERING_INJECT_BEFORE_COMMIT",
        "ENGINEERING_POSITIVE_BEFORE_COMMIT", "ENGINEERING_AFTER_COMMIT_BEFORE_RECEIPT",
        "RUNNER_V9_DIAGNOSTIC_SQL_SHAPE"
    };
    // Fixed public SQL diagnostics and guards inventoried in the versioned publication flow.
    // Unknown numbers stay null; raw messages are never serialized.
    internal static readonly HashSet<int> SqlNumbers = [-2, 102, 156, 207, 208, 229, 245, 515, 547, 701, 1101, 1105,
        1205, 1222, 2601, 2627, 2628, 3930, 3960, 5304, 8115, 8152, 8645, 9002,
        51100, 51101, 51103, 51104, 51105, 51106, 51107, 51108, 51109, 51110, 51801, 51803,
        51804, 51805, 51806, 51807, 51808, 51809, 51810, 51811, 51812, 51813, 51814, 51815,
        51816, 51817, 51818, 51819, 51820, 51821, 51822, 51825, 51826, 51830, 51831, 51832,
        51835, 51940, 51941, 51956, 51957, 51960, 51965, 52980, 52981, 52982, 52983, 52984,
        52985, 52990, 53005];
    internal sealed record Entry(int Schema, int Arm, int Cut, int Sequence, long ElapsedMs, string Operation,
        string Category, string Code, int? SqlNumber, string? Guard, string Transaction, string Publication, long? ServerUs);

    private readonly int arm, cut, sequence;
    private readonly Stopwatch clock = Stopwatch.StartNew();
    private readonly object gate = new();
    private StreamWriter? writer;
    private string operation = "unobserved";
    private bool committed;
    internal long Written { get; private set; }
    internal bool Unavailable { get; private set; }

    internal ThresholdCutDiagnostics(string path, int arm, int cut, int sequence = 1)
    {
        this.arm = arm; this.cut = cut; this.sequence = sequence;
        try
        {
            if (arm is not (3 or 4) || cut is < 1 or > 16 || sequence is < 1 or > 10000) throw new InvalidDataException();
            writer = new StreamWriter(new FileStream(path, FileMode.CreateNew, FileAccess.Write, FileShare.Read));
            Write(null);
        }
        catch { Unavailable = true; }
    }

    internal void Phase(string value)
    {
        lock(gate)
        {
            operation = Operations.Contains(value) ? value : "unobserved";
            Write(null);
        }
    }
    internal void PublicationReturned()
    {
        lock(gate)
        {
            committed = true;
            Phase("publication-returned");
        }
    }
    internal void Failed(Exception error) => Write(error);

    internal void SqlPhase(string value,long serverUs)
    {
        lock(gate)
        {
            operation=Operations.Contains(value) ? value : "unobserved";
            Write(null,serverUs);
        }
    }

    internal static Entry Describe(int arm, int cut, long elapsed, string operation, Exception? error, bool committed, int sequence = 1, long? serverUs = null)
    {
        var category = "ok";
        int? number = null;
        string? guard = null;
        var rollback = false;
        for (Exception? e = error; e is not null; e = e.InnerException)
        {
            if (Guards.Contains(e.Message)) guard ??= e.Message;
            rollback |= e.Data["V9PublicationTransactionCondition"] as string == "SERIALIZABLE_ROLLBACK_COMPLETED";
            if (e is SqlException sql)
                foreach (SqlError value in sql.Errors)
                {
                    if (Guards.Contains(value.Message)) guard ??= value.Message;
                    if (number is null && SqlNumbers.Contains(value.Number)) number = value.Number;
                }
        }
        if (error is not null)
        {
            category = IncrementalDiagnosticPhases.Classify(error);
            for (Exception? e = error; e is not null; e = e.InnerException)
            {
                if (category == "other" && e is OperationCanceledException) category = "cancelled";
                else if (category == "other" && e is TimeoutException) category = "timeout";
                else if (e is SqlException && category == "other") category = "sql_other";
            }
        }
        var code = error is null ? "OK" : guard is not null ? "GUARD_REJECTED" : category switch
        {
            "sql_timeout" => "SQL_TIMEOUT", "deadlock" => "SQL_DEADLOCK", "cancelled" => "CANCELLED",
            "timeout" => "TIMEOUT", "memory" => "MEMORY", "disk" => "DISK",
            "sql_other" => "SQL_ERROR", "instrument_assertion" => "INSTRUMENT_ASSERTION", _ => "UNCLASSIFIED"
        };
        return new(2, arm, cut, sequence, Math.Max(0, elapsed), Operations.Contains(operation) ? operation : "unobserved",
            category, code, number, guard, committed ? "COMMIT_CONFIRMADO" : rollback ? "ROLLBACK_CONFIRMADO" : "INDETERMINADO",
            committed ? "CONFIRMADA" : "INDETERMINADO",serverUs);
    }

    private void Write(Exception? error,long? serverUs = null)
    {
        lock(gate)
        {
        if (Unavailable || writer is null) return;
        try
        {
            writer.WriteLine(JsonSerializer.Serialize(Describe(arm, cut, clock.ElapsedMilliseconds, operation, error, committed, sequence,serverUs)));
            writer.Flush();
            Written++;
        }
        catch { Unavailable = true; }
        }
    }
    public void Dispose()
    {
        lock(gate)
            try { writer?.Dispose(); } catch { Unavailable = true; }
    }
}
