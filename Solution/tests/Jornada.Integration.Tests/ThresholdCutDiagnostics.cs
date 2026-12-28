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
        "RUNNER_V9_BLOCKING_COVERAGE_STALE_OR_INCOMPLETE", "RUNNER_V9_BLOCKING_COVERAGE_RECEIPT_MISSING",
        "ENGINEERING_SCOPE", "ENGINEERING_HEAD", "ENGINEERING_CANDIDATE_AUDIT_SCOPE",
        "ENGINEERING_PRIVATE_RANK_SCOPE", "ENGINEERING_DIAGNOSTIC_FAULT_SCOPE",
        "ENGINEERING_PUBLICATION", "ENGINEERING_CENSUS", "CALIBRATOR_INDEPENDENT_PARITY",
        "RUNNER_V9_THRESHOLD_GRANT_UNAVAILABLE", "RUNNER_V9_THRESHOLD_PUBLICATION_CONTRACT",
        "RUNNER_V9_DEV_CANDIDATE_SET_MISMATCH", "RUNNER_V9_CANDIDATE_RESULT_SET_MISMATCH",
        "RUNNER_V9_DEV_GOLD_REFERENCE_MISSING", "RUNNER_V9_DEV_GOLD_REFERENCE_STALE",
        "RUNNER_V9_DEV_FROZEN_UNIVERSE_INVALID", "ENGINEERING_INJECT_BEFORE_COMMIT",
        "ENGINEERING_POSITIVE_BEFORE_COMMIT", "ENGINEERING_AFTER_COMMIT_BEFORE_RECEIPT",
        "RUNNER_V9_DIAGNOSTIC_SQL_SHAPE", "RUNNER_V9_CPF_REVIEW_ORIGIN_MISMATCH",
        "RUNNER_V9_DEV_RAW_DECISIONS_INCOMPLETE", "RUNNER_V9_THRESHOLD_INCOMPATIBLE_RESOLUTION",
        "RUNNER_V9_DEV_GOLD_LINKS_NOT_READ", "RUNNER_V9_DEV_BLOCKING_PASS_CENSUS_MISSING",
        "RUNNER_V9_THRESHOLD_DIAGNOSTIC_WITH_GRANT", "RUNNER_V9_E2E_DIAGNOSTIC_MISSING",
        "RUNNER_V9_R1_BLOCKING_PASS_OUTSIDE_UNIVERSE", "RUNNER_V9_R1_SILVER_GRAPH_OUTSIDE_UNIVERSE",
        "RUNNER_V9_R1_UNIVERSE_MISMATCH", "RUNNER_V9_R1_GROUP_INVALID",
        "RUNNER_V9_R1_GOLD_CANDIDATE_INVALID", "RUNNER_V9_R1_CANDIDATE_WITHOUT_PASS",
        "RUNNER_V9_R1_RESOLVED_WITHOUT_PASS", "RUNNER_V9_R1_RESOLVED_GOLD_UNAUTHENTICATED",
        "RUNNER_V9_R1_UNRESOLVED_HAS_DESTINATION", "RUNNER_V9_R1_GOLD_LINK_INVALID",
        "RUNNER_V9_R1_CANDIDATE_NOT_AUTHENTICATED", "RUNNER_V9_R1_FALSE_NO_CANDIDATE",
        "RUNNER_V9_R1_DECISIONS_INCOMPLETE", "ENGINEERING_COVERAGE",
        "STOCK2097_D7_CENSUS_INCONSISTENT_STOP", "STOCK2097_D7_CENSUS_MISSING",
        "STOCK2097_D7_DIAGNOSTIC_REQUIRED", "STOCK2097_D7_RECEIPT_COVERAGE",
        "STOCK2097_D7_DUPLICATE_SOURCE", "STOCK2097_PAIR_CENSUS_MISSING",
        "STOCK2097_PROPOSAL_MEMBERSHIP", "STOCK2097_FROZEN_PARAMETERS", "STOCK2097_CENSUS_MEMBERSHIP",
        "STOCK2097_INPUT_CONTRACT", "STOCK2097_GRAPH_CONTRACT", "STOCK2097_PAIR_CONTRACT"
    };
    internal static readonly IReadOnlyDictionary<string,string> Points = new Dictionary<string,string>(StringComparer.Ordinal)
    {
        ["UNOBSERVED"] = "unobserved",
        ["V9_PREPARE_CPF_TRANSLATION"] = "translation-cpf",
        ["V9_PREPARE_TRANSLATED_COVERAGE"] = "translation-coverage",
        ["V9_THRESHOLD_REGION"] = "threshold-region",
        ["V9_THRESHOLD_DIAGNOSTIC_OBSERVER"] = "diagnostic-observer",
        ["V9_THRESHOLD_GRANTED_OBSERVER"] = "granted-observer",
        ["V9_THRESHOLD_LOWER_WITNESS"] = "lower-witness",
        ["V9_THRESHOLD_RESOLUTION_GUARD"] = "resolution-guard",
        ["V9_PREPARE_FINAL_COVERAGE"] = "final-coverage",
        ["V9_PREPARE_TIMING_OBSERVER"] = "timing-observer",
        ["V9_PREPARE_DIAGNOSTIC_OBSERVER"] = "prepare-observer"
    };
    // Fixed public SQL diagnostics and guards inventoried in the versioned publication flow.
    // Unknown numbers stay null; raw messages are never serialized.
    internal static readonly HashSet<int> SqlNumbers = [-2, 102, 156, 207, 208, 229, 245, 515, 547, 701, 1101, 1105,
        1205, 53023, 1222, 2601, 2627, 2628, 3930, 3960, 5304, 8115, 8152, 8645, 9002,
        51100, 51101, 51103, 51104, 51105, 51106, 51107, 51108, 51109, 51110, 51801, 51803,
        51804, 51805, 51806, 51807, 51808, 51809, 51810, 51811, 51812, 51813, 51814, 51815,
        51816, 51817, 51818, 51819, 51820, 51821, 51822, 51825, 51826, 51830, 51831, 51832,
        51835, 51940, 51941, 51956, 51957, 51960, 51965, 52980, 52981, 52982, 52983, 52984,
        52970, 52971, 52972, 52973, 53071, 53072, 53073, 52985, 52990, 53005];
    internal sealed record Entry(int Schema, int Arm, int Cut, int Sequence, long ElapsedMs, string Operation,
        string Category, string Code, int? SqlNumber, string? Guard, string Transaction, string Publication, long? ServerUs,
        string? ExceptionType = null, string? CodePoint = null, string? Phase = null, string? Subphase = null,
        string? SecondaryExceptionType = null, string? SecondaryGuard = null);

    private readonly int arm, cut, sequence;
    private readonly Stopwatch clock = Stopwatch.StartNew();
    private readonly object gate = new();
    private StreamWriter? writer;
    private string operation = "unobserved";
    private bool committed;
    private string point = "UNOBSERVED", firstFailurePoint = "UNOBSERVED";
    private Exception? firstFailure, secondaryFailure;
    internal long Written { get; private set; }
    internal bool Unavailable { get; private set; }

    internal ThresholdCutDiagnostics(string path, int arm, int cut, int sequence = 1, int maximumCut = 16)
    {
        this.arm = arm; this.cut = cut; this.sequence = sequence;
        try
        {
            if (arm is not (3 or 4) || cut < 1 || maximumCut is not (16 or 32 or 80) || cut > maximumCut || sequence is < 1 or > 10000) throw new InvalidDataException();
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
            point = "UNOBSERVED";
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
    internal void Point(string value)
    {
        lock(gate)
        {
            point = Points.ContainsKey(value) ? value : "UNOBSERVED";
            Write(null);
        }
    }

    internal void Failed(Exception error)
    {
        lock(gate)
        {
            if (firstFailure is null) { firstFailure = error; firstFailurePoint = point; }
            else if (!ReferenceEquals(firstFailure,error)) secondaryFailure = error;
            Write(firstFailure);
        }
    }

    internal void SqlPhase(string value,long serverUs)
    {
        lock(gate)
        {
            operation=Operations.Contains(value) ? value : "unobserved";
            Write(null,serverUs);
        }
    }

    private static IEnumerable<Exception> ExceptionTree(Exception? error)
    {
        var pending = new Stack<Exception>();
        var seen = new HashSet<Exception>(ReferenceEqualityComparer.Instance);
        if (error is not null) pending.Push(error);
        while (pending.TryPop(out var next) && seen.Count < 64)
        {
            if (!seen.Add(next)) continue;
            yield return next;
            if (next is AggregateException aggregate)
                foreach (var inner in aggregate.InnerExceptions.Reverse()) pending.Push(inner);
            else if (next.InnerException is { } inner) pending.Push(inner);
        }
    }

    private static string AllowedType(Exception? error) => error switch
    {
        null => "none", InvalidDataException => "InvalidDataException", SqlException => "SqlException",
        OperationCanceledException => "OperationCanceledException", TimeoutException => "TimeoutException",
        OutOfMemoryException => "OutOfMemoryException", IOException => "IOException",
        ArgumentException => "ArgumentException", InvalidOperationException => "InvalidOperationException",
        NullReferenceException => "NullReferenceException", AggregateException => "AggregateException",
        _ => "unknown"
    };

    internal static Entry Describe(int arm, int cut, long elapsed, string operation, Exception? error, bool committed,
        int sequence = 1, long? serverUs = null, string point = "UNOBSERVED", Exception? secondary = null)
    {
        var category = "ok";
        int? number = null;
        string? guard = null;
        var rollback = false;
        var selectedError = error;
        foreach (var e in ExceptionTree(error))
        {
            if (guard is null && Guards.Contains(e.Message)) { guard = e.Message; selectedError = e; }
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
            foreach (var e in ExceptionTree(error))
            {
                if (category == "other" && e is OperationCanceledException) category = "cancelled";
                else if (category == "other" && e is TimeoutException) category = "timeout";
                else if (e is SqlException && category == "other") category = "sql_other";
            }
        }
        if (guard is not null) category = "contract_guard";
        var code = error is null ? "OK" : guard is not null ? "GUARD_REJECTED" : category switch
        {
            "sql_timeout" => "SQL_TIMEOUT", "deadlock" => "SQL_DEADLOCK", "cancelled" => "CANCELLED",
            "timeout" => "TIMEOUT", "memory" => "MEMORY", "disk" => "DISK",
            "sql_other" => "SQL_ERROR", "instrument_assertion" => "INSTRUMENT_ASSERTION", _ => "UNCLASSIFIED"
        };
        // A guard can be thrown at more than one site. Only an observed
        // context identifies the site; never infer it from the guard text.
        point = Points.ContainsKey(point) ? point : "UNOBSERVED";
        var secondaryGuard = ExceptionTree(secondary).Select(e => e.Message).FirstOrDefault(Guards.Contains);
        var phase = Operations.Contains(operation) ? operation : "unobserved";
        return new(3, arm, cut, sequence, Math.Max(0, elapsed), phase,
            category, code, number, guard, committed ? "COMMIT_CONFIRMADO" : rollback ? "ROLLBACK_CONFIRMADO" : "INDETERMINADO",
            committed ? "CONFIRMADA" : "INDETERMINADO",serverUs,
            AllowedType(selectedError),point,phase,Points[point],AllowedType(secondary),secondaryGuard);
    }

    private void Write(Exception? error,long? serverUs = null)
    {
        lock(gate)
        {
        if (Unavailable || writer is null) return;
        try
        {
            writer.WriteLine(JsonSerializer.Serialize(Describe(arm, cut, clock.ElapsedMilliseconds, operation,
                firstFailure ?? error, committed, sequence,serverUs,firstFailure is null ? point : firstFailurePoint,secondaryFailure)));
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
